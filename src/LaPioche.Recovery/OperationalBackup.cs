using Microsoft.Data.Sqlite;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

internal sealed record OperationalBackupRequest(bool confirmed);
internal sealed record OperationalBackupResult(string id,long bytes,int tables,long rows,string status);

internal sealed partial class RecoveryStore
{
    // Full logical database parity, including the newer operational tables and schema.
    // No row values, credentials or private file paths leave this method.
    static (string digest,int tables,long rows) FullSnapshot(SqliteConnection c)
    {
        using var t=c.BeginTransaction(deferred:true);
        using var hash=IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
        void Add(object value)=>hash.AppendData(Encoding.UTF8.GetBytes(JsonSerializer.Serialize(value)+"\n"));
        var tables=new List<string>();long rows=0;
        using(var cmd=Command(c,t,"SELECT type,name,sql FROM sqlite_schema ORDER BY type,name"))
        using(var reader=cmd.ExecuteReader())while(reader.Read()){
            Add(new[]{reader.GetString(0),reader.GetString(1),reader.IsDBNull(2)?null:reader.GetString(2)});
            if(reader.GetString(0)=="table")tables.Add(reader.GetString(1));
        }
        foreach(var table in tables){
            var quoted="\""+table.Replace("\"","\"\"")+"\"";
            int columns;
            using(var cmd=Command(c,t,"SELECT * FROM "+quoted+" LIMIT 0"))
            using(var reader=cmd.ExecuteReader())columns=reader.FieldCount;
            Add(table);
            using var query=Command(c,t,"SELECT * FROM "+quoted+" ORDER BY "+string.Join(",",Enumerable.Range(1,columns)));
            using var row=query.ExecuteReader();
            while(row.Read()){
                var values=new object[row.FieldCount];row.GetValues(values);
                Add(values.Select(v=>v is DBNull?null:v).ToArray());rows++;
            }
        }
        t.Commit();return (Convert.ToHexString(hash.GetHashAndReset()),tables.Count,rows);
    }

    internal OperationalBackupResult CreateOperationalBackup(string backupConnection,Scenario backupFixture,string backupFixtureHash)
    {
        // Called under the existing host gate. Unique private paths only; never replace the live DB.
        var root=Path.GetDirectoryName(Path.GetFullPath(new SqliteConnectionStringBuilder(backupConnection).DataSource))!;
        var id=Guid.NewGuid().ToString("N");
        var pending=Path.Combine(root,"backup-pending-"+id);
        var complete=Path.Combine(root,"backup-verified-"+id);
        Directory.CreateDirectory(pending);
        var backup=Path.Combine(pending,"backup.db");
        var restored=Path.Combine(pending,"restored.db");
        string CopyConnection(string path)=>new SqliteConnectionStringBuilder(backupConnection){DataSource=path,Mode=SqliteOpenMode.ReadWrite,Pooling=false}.ToString();
        void Copy(SqliteConnection source,string path){
            using(var file=new FileStream(path,FileMode.CreateNew,FileAccess.Write,FileShare.None)){}
            using var destination=new SqliteConnection(CopyConnection(path));destination.Open();source.BackupDatabase(destination);
        }
        (string digest,int tables,long rows) before;
        using(var source=Open()){
            Verify(source);before=FullSnapshot(source);Copy(source,backup);
            Need(FullSnapshot(source)==before,"BACKUP_SOURCE_CHANGED");
        }
        var backupStore=new RecoveryStore(CopyConnection(backup),backupFixture,backupFixtureHash);
        using(var saved=backupStore.Open()){
            backupStore.Verify(saved);Need(FullSnapshot(saved)==before,"BACKUP_PARITY");Copy(saved,restored);
        }
        var restoreStore=new RecoveryStore(CopyConnection(restored),backupFixture,backupFixtureHash);
        using(var isolated=restoreStore.Open()){
            restoreStore.Verify(isolated);Need(FullSnapshot(isolated)==before,"ISOLATED_RESTORE_PARITY");
        }
        var result=new OperationalBackupResult(id,new FileInfo(backup).Length,before.tables,before.rows,"verified");
        File.WriteAllText(Path.Combine(pending,"receipt.json"),JsonSerializer.Serialize(new{result,logicalDigest=before.digest,createdUtc=DateTimeOffset.UtcNow}));
        Directory.Move(pending,complete);
        return result;
    }
}

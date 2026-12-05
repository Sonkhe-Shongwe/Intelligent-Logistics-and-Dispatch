// D205: explicit Identity schema admission for the bounded fictional fixture.
using Microsoft.Data.Sqlite;
using Microsoft.EntityFrameworkCore;

internal static class IdentitySchema
{
    const string Migration="identity-v1";
    static void Need(bool ok,string code){if(!ok)throw new InvalidOperationException(code);}
    static SqliteConnection Open(string connection)
    {
        var db=new SqliteConnection(connection);db.Open();return db;
    }
    static string Scalar(SqliteConnection db,SqliteTransaction? tx,string sql)
    {
        using var cmd=db.CreateCommand();cmd.Transaction=tx;cmd.CommandText=sql;
        return Convert.ToString(cmd.ExecuteScalar(),System.Globalization.CultureInfo.InvariantCulture)??"";
    }
    static void Exec(SqliteConnection db,SqliteTransaction tx,string sql)
    {
        using var cmd=db.CreateCommand();cmd.Transaction=tx;cmd.CommandText=sql;cmd.ExecuteNonQuery();
    }
    static string[] Catalogue(SqliteConnection db,SqliteTransaction? tx)
    {
        using var cmd=db.CreateCommand();cmd.Transaction=tx;
        cmd.CommandText="SELECT type,name,tbl_name,sql FROM sqlite_master WHERE (name LIKE 'AspNet%' OR tbl_name LIKE 'AspNet%') AND sql IS NOT NULL ORDER BY type,name";
        using var reader=cmd.ExecuteReader();var rows=new List<string>();
        while(reader.Read())rows.Add(System.Text.Json.JsonSerializer.Serialize(new[]{reader.GetString(0),reader.GetString(1),reader.GetString(2),reader.GetString(3)}));
        return rows.ToArray();
    }
    static void RequireCatalogue(SqliteConnection db,SqliteTransaction? tx)
    {
        // Use the exact pinned provider/model as the reference, not a handwritten clone.
        using var reference=Open("Data Source=:memory:;Foreign Keys=True;Pooling=False");
        using var model=new ProofDb(new DbContextOptionsBuilder<ProofDb>().UseSqlite(reference).Options);
        Need(model.Database.EnsureCreated(),"IDENTITY_REFERENCE");
        var expected=Catalogue(reference,null);
        Need(expected.Length>0&&Catalogue(db,tx).SequenceEqual(expected),"IDENTITY_CATALOGUE");
    }
    static void RequireFixture(SqliteConnection db,SqliteTransaction? tx)
    {
        Need(Scalar(db,tx,"SELECT count(*) FROM AspNetUsers")=="1"&&
             Scalar(db,tx,"SELECT count(*) FROM AspNetUsers WHERE UserName='fictional-writer' AND PasswordHash IS NOT NULL AND SecurityStamp IS NOT NULL")=="1"&&
             Scalar(db,tx,"SELECT count(*) FROM AspNetRoles")=="1"&&
             Scalar(db,tx,"SELECT count(*) FROM AspNetUserRoles ur JOIN AspNetUsers u ON ur.UserId=u.Id JOIN AspNetRoles r ON ur.RoleId=r.Id WHERE u.UserName='fictional-writer' AND r.Name='writer'")=="1","IDENTITY_FIXTURE");
    }
    static bool HasHistory(SqliteConnection db,SqliteTransaction? tx)=>
        Scalar(db,tx,"SELECT count(*) FROM sqlite_master WHERE name='p_identity_schema_history'")!="0";
    static void RequireHistory(SqliteConnection db,SqliteTransaction? tx)
    {
        Need(HasHistory(db,tx),"IDENTITY_SCHEMA_MISSING");
        Need(Scalar(db,tx,"SELECT count(*) FROM p_identity_schema_history")=="1"&&
             Scalar(db,tx,"SELECT count(*) FROM p_identity_schema_history WHERE version=1 AND migration='identity-v1'")=="1","IDENTITY_SCHEMA_VERSION");
    }
    static void AddHistory(SqliteConnection db,SqliteTransaction tx)
    {
        Need(!HasHistory(db,tx),"IDENTITY_SCHEMA_EXISTS");
        Exec(db,tx,"CREATE TABLE p_identity_schema_history(version INTEGER PRIMARY KEY, migration TEXT NOT NULL)");
        Exec(db,tx,"INSERT INTO p_identity_schema_history VALUES(1,'"+Migration+"')");
        RequireHistory(db,tx);
    }
    internal static void Admit(string connection,bool fresh)
    {
        using var db=Open(connection);using var tx=db.BeginTransaction(deferred:!fresh);
        RequireCatalogue(db,tx);RequireFixture(db,tx);
        if(fresh)AddHistory(db,tx);else RequireHistory(db,tx);
        tx.Commit();
    }
    // Explicit stopped, isolated known-fixture migration only. Never invoked by a request
    // or automatic startup. Preserve a newly reserved backup before writing the marker.
    internal static void AdoptLegacy(string connection,string destination)
    {
        using var db=Open(connection);
        RequireCatalogue(db,null);RequireFixture(db,null);
        Need(!HasHistory(db,null),"IDENTITY_SCHEMA_EXISTS");
        Need(Scalar(db,null,"PRAGMA integrity_check")=="ok","IDENTITY_INTEGRITY");
        var src=Path.GetFullPath(new SqliteConnectionStringBuilder(connection).DataSource);
        var dst=Path.GetFullPath(destination);
        Need(!string.Equals(src,dst,StringComparison.OrdinalIgnoreCase),"IDENTITY_BACKUP_SOURCE");
        using(var reservation=new FileStream(dst,FileMode.CreateNew,FileAccess.Write,FileShare.None)){}
        using(var backup=Open(new SqliteConnectionStringBuilder(connection){DataSource=dst,Mode=SqliteOpenMode.ReadWrite}.ToString())){
            db.BackupDatabase(backup);RequireCatalogue(backup,null);RequireFixture(backup,null);
            Need(!HasHistory(backup,null)&&Scalar(backup,null,"PRAGMA integrity_check")=="ok","IDENTITY_BACKUP");
        }
        using var tx=db.BeginTransaction(deferred:false);
        RequireCatalogue(db,tx);RequireFixture(db,tx);AddHistory(db,tx);tx.Commit();
        Admit(connection,false);
    }
}

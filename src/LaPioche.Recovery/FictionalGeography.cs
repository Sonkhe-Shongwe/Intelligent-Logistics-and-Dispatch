internal sealed partial class RecoveryStore
{
    // Authored fictional locations, not geocoded addresses or surveyed sites.
    // Match kind, ID and province exactly; no province-centroid substitution for unknown entities.
    // Coordinates are independent of the artificial scenario distance matrix.
    static readonly Dictionary<(string kind,string id,string province),(double lat,double lon)> FictionalCoordinates=new()
    {
        [("Facility","FAC-03","KwaZulu-Natal")]=(-29.87,30.94),
        [("Customer","CUS-01","Gauteng")]=(-25.78,28.12),
        [("Customer","CUS-02","Mpumalanga")]=(-25.48,30.91),
        [("Facility","NAT-FAC-001","Eastern Cape")]=(-33.85,25.55),
        [("Customer","NAT-CUS-001","Eastern Cape")]=(-33.93,25.66),
        [("Facility","NAT-FAC-002","Free State")]=(-29.09,26.18),
        [("Customer","NAT-CUS-002","Free State")]=(-29.20,26.27),
        [("Facility","NAT-FAC-003","KwaZulu-Natal")]=(-29.58,30.34),
        [("Customer","NAT-CUS-003","KwaZulu-Natal")]=(-29.72,30.51),
        [("Facility","NAT-FAC-004","Limpopo")]=(-23.89,29.42),
        [("Customer","NAT-CUS-004","Limpopo")]=(-24.01,29.52),
        [("Facility","NAT-FAC-005","Mpumalanga")]=(-25.41,30.95),
        [("Customer","NAT-CUS-005","Mpumalanga")]=(-25.53,31.05),
        [("Facility","NAT-FAC-006","North West")]=(-25.66,27.18),
        [("Customer","NAT-CUS-006","North West")]=(-25.79,27.32),
        [("Facility","NAT-FAC-007","Northern Cape")]=(-28.69,24.70),
        [("Customer","NAT-CUS-007","Northern Cape")]=(-28.83,24.83),
        [("Facility","NAT-FAC-008","Western Cape")]=(-33.87,18.55),
        [("Customer","NAT-CUS-008","Western Cape")]=(-33.99,18.69)
    };
}

# MX-06 | H02 geometry and directions request contract

9 December 2026. Owner confirmed existing Basic account active, no billing, payment method, paid trial or upgrade, at least four Directions requests remaining, and continuation under strict R0 and all requirements. Owner statement, not independent dashboard or billing inspection. No new traffic/activation, no key collected. Confirmation applies at stated time; recheck at actual invocation if stale. Public plan/terms already reconciled. D245 and D246 manual application testing pause retained.

## New independently documented geographic anchor

[Architectural heritage catalogue, Railway Bridge, Muizenberg](https://artefacts.co.za/main/Buildings/bldgframes_mob.php?bldgid=12343) returned search-indexed coordinate 34°06'23.97" S, 18°28'07.67" E, with 2014 photograph attribution. DMS conversion: lat -34.1066583333, lon 18.4687972222. Direct page open failed; not a surveyed road centreline, not an approach waypoint or claimed current precision. Do not send this anchor to routing as a waypoint. [City laser warning notice](https://www.capetown.gov.za/media-and-news/city-s-first-ever-3d-laser-detection-system-installed-in-muizenberg/) indexed text independently corroborates 2.5 m restriction and Main Road/Atlantic Road relationship; [2022 notice](https://prd-wa-sa-digitas-coct-cecga8e9crbfajf3.southafricanorth-01.azurewebsites.net/media-and-news/overhead-warning-signs-to-be-installed-along-atlantic-road-approach-to-muizenberg-railway-bridge/) corroborates both approaches and no bridge alteration in that signage work. Previous November 2026 incident evidence retained. No current survey or clearance verification.

[City open data road centreline layer 94](https://citymaps.capetown.gov.za/agsext/rest/services/Theme_Based/Open_Data_Service/MapServer/94) and [layer 8](https://citymaps.capetown.gov.za/agsext/rest/services/Theme_Based/ODP_SPLIT_6/FeatureServer/8) describe actual line geometry, intersections, direction, road keys, one-way and z-level fields. [Layer metadata](https://www.arcgis.com/sharing/rest/content/items/43fbfe1e262e4b0fbc2945bd6593a411/info/metadata/metadata.xml?format=default&output=html) credits City and references Terms of Use. [Portal](https://odp-cctegis.opendata.arcgis.com/) notes amended terms; [specific terms](https://www.capetown.gov.za/General/Terms-of-use-open-data) unreadable in public reader. General website terms are not sufficient dataset permission. No municipal layer feature data downloaded or queried; no map/graph acquisition, no raw geometry committed. Obtain terms or use another explicitly licensed narrow read-only reference, such as bounded ODbL map-way inspection, within actual authority. Avoid bulk map queries or copying third-party tiles. Need road-level west/east approach points beyond restricted segment, exact crossing and alternative road continuity, independent sign/source applicability and recorded precision. A named street or bridge-centre pin is not proof of either approach.

## Exact source-level request shape

[ORS v10.1.2 RouteRequest](https://github.com/GIScience/openrouteservice/blob/v10.1.2/ors-api/src/main/java/org/heigit/ors/api/requests/routing/RouteRequest.java) blob 895854d737d985815e32d8c057d5e69c8ed9753b confirms WGS84 lon/lat pairs, preference, units, geometry, instructions and search radii. [Restrictions](https://github.com/GIScience/openrouteservice/blob/v10.1.2/ors-api/src/main/java/org/heigit/ors/api/requests/routing/RequestProfileParamsRestrictions.java) blob 1dfe3c2038c0927e1f78025bc5b9393c69e94e7a confirms length,width,height in metres; weight,axleload in tons; hazmat boolean. [RoutingAPI](https://github.com/GIScience/openrouteservice/blob/v10.1.2/ors-api/src/main/java/org/heigit/ors/api/controllers/RoutingAPI.java) blob 5a48a2205b1e5deaa29ffb4f2fbc31efe9975d41 confirms POST /v2/directions/{profile}/geojson. [Official migration announcement](https://ask.openrouteservice.org/t/url-api-openrouteservice-org-removed/8189) states old API removed 24 November; use current api.heigit.org/openrouteservice prefix, confirm exact reviewed transport path before activation. Public source is not hosted runtime version evidence.

Proposed body schema, deliberately not executable JSON (null coordinate and radius placeholders, no credential or request hashes):

```json
{
  "coordinates": null,
  "preference": "fastest",
  "units": "m",
  "geometry": true,
  "instructions": true,
  "radiuses": null,
  "options": {
    "vehicle_type": "hgv",
    "profile_params": {
      "restrictions": {
        "length": 6.0, "width": 2.0, "height": 2.2,
        "weight": 3.5, "axleload": 2.0, "hazmat": false
      }
    }
  }
}
```

Use exactly two independently verified endpoints and finite radii derived from road-level precision; reverse coordinate/radius order for reverse cases, vary only height 2.2 vs 3.5. Four total attempts as prior proposal, low then high in each direction; stop first failed or inconclusive pair, no retry. No extra requests for snap/status; no actual calls. [Extra Info docs](https://giscience.github.io/openrouteservice/api-reference/endpoints/directions/extra-info/) public opened content displayed v9.7.1 and table did not mark osmid as available for HGV; newer indexed description differs. Do not require or rely on returned OSM way IDs; not confirmed hosted support. Independent topology and ordered geometry must supply oracle, optional road identity evidence only if actually returned and validated. No result inferred from API echo.

## Evaluation and output boundaries

Validate HTTP status, bounded response, GeoJSON LineString, finite ordered lon/lat, start/end snap distances, positive distance/duration and explicit units, metadata profile/service, graph version/date, consistency within pair and exact request echo where present. Independent crossing requires contiguous traversal through both road-side control gates and the grade-separated road-level segment in the expected direction, with tolerance frozen against verified precision; point proximity alone insufficient. Ambiguous crossing/snap, missing or conflicting version, absent geometry or unrelated API error => HOLD. Only specific validated no-route outcome may qualify as high-profile avoidance when positive traverses same segment and high restrictions are sole change. Both low paths not traversing => INCONCLUSIVE. High path traversing => FAIL. No positive result from no route on both. No full truck legality or broader weight/width/axle/hazmat/coverage claims.

Reuse historical standard-library transport and watchdog design only after exact source/body/schema review; earlier Stage B/C1 activation consumed and must never replay. [Historical transport review](m0/P0_10_HEIGIT_STAGE_A_TRANSPORT_REVIEW.md) establishes mocked TLS and caps; [C1 review](m0/P0_10_HEIGIT_C1_ACTIVATION_REVIEW_2026-12-02.md) records separate non-echo private invocation and watchdog. No new runner/credential transfer. Proposed transient-only inspection with minimal attributed derived verdict receipt; no retained raw response, geometry cache or public payload. Scope-specific rights disposition and distinct explicit execution approval still required. Current account owner confirmation resolves only entitlement prerequisite; exact independent approach geometry is outstanding. No test invocation, code/CI change or acceptance. Strict R0.

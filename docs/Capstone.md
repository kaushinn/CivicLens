# CivicLens capstone

## Synopsis

Citizens can describe a broken road or drain but often cannot see which department received their complaint or what action followed. CivicLens links location and photographic evidence to a municipal case, preserves a public record of progress and gives officers an explainable starting point for prioritization.

The objectives are fast submission on a phone, traceable department ownership, evidence-based local AI assessment and a measurable resolution process. The citizen portal captures and tracks incidents. The municipal workspace triages, assigns and closes cases. Administration manages scoped accounts. Analytics summarizes operational workload and closure times.

## System architecture

```mermaid
flowchart TD
    Phone["Phone browser"] --> TLS["Wi-Fi HTTPS proxy"]
    TLS --> App["Gunicorn and Flask"]
    Mac["Mac browser"] --> App
    App --> UI["React and Leaflet assets"]
    App --> DB[("PostgreSQL")]
    Worker["Single Python review worker"] --> DB
    Worker --> Model["Ollama / Gemma 3"]
    Phone --> Tiles["OpenStreetMap tiles"]
    Mac --> Tiles
```

The report transaction stores the photo, issue pin, available capture GPS and a pending flag together. A unique submission key makes repeated requests for one submission return the same tracking ID. The worker uses a PostgreSQL advisory lock to review one job at a time. Its final update records the result and clears the pending flag together. An interruption can repeat inference but cannot produce a second report. A separate officer-reviewed flag protects manual priority decisions.

## Database relationships

```mermaid
erDiagram
    DEPARTMENTS ||--o{ STAFF : scopes
    DEPARTMENTS o|--o{ REPORTS : receives
    STAFF o|--o{ REPORTS : assigned
    REPORTS ||--o{ EVENTS : records
    STAFF o|--o{ EVENTS : authors
    REPORTS ||--o{ LINKED_REPORTS : first_case
    REPORTS ||--o{ LINKED_REPORTS : second_case
```

The administrator has no department requirement. Reports store both operational and suggested priorities, two locations, evidence, and current resolution. Events distinguish public updates from staff audit entries. A sorted pair of report IDs uniquely identifies a confirmed duplicate link. Existing cases keep their IDs and binary photos. Earlier status changes without recorded timestamps cannot be reconstructed.

## Five-minute demonstration

| Time | Action | What to point out |
|---|---|---|
| 0:00–0:45 | Open the public portal on a phone. Photograph a civic issue or use a clearly identified practice scene. | Explain how original capture GPS and editable issue location differ. |
| 0:45–1:15 | Choose category and impact, add an observation and submit. Copy the ID. | A citizen gets a receipt before AI inference finishes. |
| 1:15–2:10 | Open Municipal on the Mac. Locate the report in Queue and Map. | Read the evidence, current priority and model status. If analysis is slow, continue the workflow and revisit it. |
| 2:10–3:05 | Start review, select a department and officer, and assign the case. | Show the AI recommendation separately from a confirmed officer decision. |
| 3:05–4:05 | Use the officer account. Set In progress, add a public update and an internal note. Resolve with a summary. | The municipal history records actions and actors. |
| 4:05–5:00 | Track the ID on the phone. Open Analytics on the Mac. | Compare the public timeline with the staff history. Show the filtered queue and median resolution metric. |

## Evaluation and limitations

For model evaluation, collect consented or staged photos and independent officer labels. Record suggested priority, officer label, disagreements and missed urgent cases. No accuracy percentage is claimed. CPU inference time varies with model availability and Docker memory. Photos and notes may be ambiguous. Officers decide the operational priority. Location accuracy and map availability depend on device permissions and connectivity. This is a local college demonstration with no live integration to a municipal authority or emergency dispatch system.

## Verification performed for this release

The React production bundle and Docker Compose configuration validated. Eleven automated tests passed, using Flask’s test client and an embedded PostgreSQL engine through a test adapter. They covered migration from the original table, duplicate submission keys, GPS preservation, department scope, private notes, the full case workflow, duplicate linking, demo seeding, analytics, and simulated AI success and failure. A saved report and its timeline were reopened from disk in a separate application and database process. Live Gemma results, browser GPS accuracy, touch gestures, LAN certificate trust and Docker Desktop container restarts still require a device test. The upgrade installer runs the tests again against the native PostgreSQL service before opening the app.

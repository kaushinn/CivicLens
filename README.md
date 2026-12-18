# CivicLens — AI-Assisted Civic Issue Reporting and Municipal Response System

CivicLens connects a phone-based citizen report with an accountable municipal response. React and Leaflet run in the browser. Flask and PostgreSQL serve reports. An independent Python worker asks Ollama to review the photo and citizen account locally.

## Run directly in VS Code

Open this folder, run `bash scripts/setup-mac.sh` once, then press F5 and open http://localhost:8081. See [VS Code setup and data transfer](docs/VSCode.md) for native AI, credentials and optional migration.

## Upgrade the existing Mac project

1. Start Docker Desktop. Extract the complete capstone ZIP.
2. Double-click **Upgrade existing CivicLens.command** beside the enclosed CivicLens folder. The installer targets `~/Desktop/CivicLens`, takes a PostgreSQL dump and copies the previous source into a private backup beside your project, then builds and starts the new containers. It keeps your .env, project directory, database volume, downloaded model, and current phone certificate. The update needs internet to fetch the initial Leaflet dependency if it is uncached.
3. Open **http://localhost:8080**. Click **Municipal**. Use **admin** and the existing officer password listed in your project's .env as OFFICER_PASSWORD. This bootstraps the administrator only once. Previously signed-in browsers must sign in again.
4. In **Teams**, create an officer, choose a department, and set a password. Officers see cases in their department. An administrator triages unassigned reports and routes them to a department.

For this installation, subsequent starts require only Docker Desktop and a double-click on **start.command** inside the existing Desktop/CivicLens directory. The equivalent commands are:

    cd ~/Desktop/CivicLens
    docker compose up -d

To stop services and retain data, use `docker compose down`. Rebuild after source changes with `docker compose up -d --build`. If a previously running phone proxy displays 502 after an app rebuild, reopen phone-test.command.

## Clean installation

If starting with an empty project, place the enclosed CivicLens folder in Desktop and open start.command. The launcher generates local secrets and displays the initial admin password. Download the vision model once:

    cd ~/Desktop/CivicLens
    docker compose exec ollama ollama pull gemma3:4b

The application queues analysis and accepts reports while the model is loading. A failed review records the impact-based fallback. A signed-in officer can click **Retry AI review** after the model becomes available.

## Phone camera and GPS

Connect both devices to the same Wi-Fi and open **phone-test.command** in the project. Open the printed HTTPS address on the phone. For first-time setup, transfer only the public CivicLens-phone.cer that Finder highlights and install it on the phone. On iPhone, enable trust in Settings → General → About → Certificate Trust Settings. On Android, use the certificate installation settings. Existing trusted certificates are reused while valid for the current Mac address on the LAN. If the IP changes, repeat setup. Remove the test certificate when the demo is over.

In Report, tap Open camera, capture the scene and allow location access. Compare the GPS accuracy and original photo location with the editable issue pin. For an uploaded photo or denied GPS request, tap the map or enter the coordinates. GPS accuracy depends on the phone and surroundings. The initial map viewport is Bhilai; it never silently submits those coordinates. Offline tile errors leave the coordinate fields and municipal report list usable.

## Staff actions and privacy

Administrators can rename departments and create, edit, deactivate or reset officer accounts. An officer belongs to one department. All list, photo, detail, action, analytics and CSV queries apply the same department boundary. A department cannot be transferred by an officer. Check **Confirm this priority** to keep the current operational priority while AI is pending. Changes to priority automatically count as an officer decision.

Submission returns a random tracking ID. Keep it as a private receipt. Anyone holding it can see the public timeline and completion photo; the citizen's original incident photo, internal notes and actor identities are limited to staff. The five stages are Submitted, Under review, Assigned, In progress and Resolved. Assignment requires a department and active officer. Closing requires a public resolution summary. Reopening returns the case to Under review with a public reason.

Map matching uses the issue coordinates, same category, a seven-day window and a 150 m radius. A staff member must confirm each link. Both reports retain their tracking IDs. Matching occurs only among reports visible to the current staff member.

## Optional demonstration and testing

Run these from the existing project folder:

    docker compose exec app python seed.py
    sh test.command

The seed command is opt-in and repeatable. Its six fictional records have DEMO tracking IDs, labeled placeholder images and demo badges. They appear in analytics. Tests create an isolated temporary schema, then remove it. They do not submit reports to your live queue. Unit-only checks also run with standard Python:

    python3 -m unittest tests.test_rules -v

For a physical persistence check, submit a report, save the tracking ID and run `docker compose restart app db worker`. After PostgreSQL is healthy, open Track and look up that ID. The worker retries an interrupted pending analysis after restarting. Also check one physical GPS capture, a manually moved issue pin, an officer update and a real Gemma recommendation on your Mac.

## Backups

To save the database including photos, staff and case histories:

    cd ~/Desktop/CivicLens
    (umask 077 && docker compose exec -T db pg_dump -U civic -Fc civic > civic-backup.dump)

Keep the dump and .env private. Never place them in a publicly shared archive. Verify a backup by restoring to a **new** database with a unique name and listing its reports:

    docker compose exec -T db createdb -U civic civic_restore_check
    docker compose exec -T db pg_restore -U civic -d civic_restore_check < civic-backup.dump
    docker compose exec -T db psql -U civic -d civic_restore_check -c 'SELECT count(*) FROM reports'

The reports and models volumes remain attached to the original Compose project name. Running from a renamed folder may select different volumes. For disaster recovery, restore a dump to an empty database and point a separate installation to it. The model can be downloaded again independently.

## Troubleshooting

| Symptom | Check |
|---|---|
| Reports missing after upgrade | Start from the original Desktop/CivicLens project and run docker compose ls and docker volume ls to check the project name. |
| Analysis stays pending | Run docker compose ps and docker compose logs --tail=50 worker ollama. Use docker compose exec ollama ollama list to confirm gemma3:4b. |
| Local AI unavailable | Allow Docker enough RAM to load the model, close unused apps, confirm the model exists and click Retry AI review. The submission is already saved. |
| Officer sees no cases | Sign in as admin and route a case to the officer's department. |
| GPS or camera unavailable | Check browser permissions and the trusted phone HTTPS address. Use manual map selection or photo upload when needed. |
| Blank map | OpenStreetMap tiles require internet. Use the queue and coordinates during an offline demonstration. |

Architecture, schema, synopsis and presentation notes are in **docs/Capstone.md**.

For the current Mac/phone workflows, including offline drafts, visual matching and AI-assisted casework, see [the upgrade guide](docs/Upgrade.md).

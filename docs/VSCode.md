# Run CivicLens on your Mac in VS Code

Open the extracted CivicLens folder itself in VS Code with File → Open Folder. Select Terminal → New Terminal and run:

    bash scripts/setup-mac.sh

The setup installs PostgreSQL 17 and Ollama with Homebrew if missing, prepares Python and React, and creates a private local PostgreSQL cluster. Press F5 and select **CivicLens on my Mac**. Open http://localhost:8081. The terminal equivalent is **bash scripts/dev-mac.sh**. React edits rebuild automatically; refresh the browser. Flask reloads Python changes. Restart the session after changing worker code.

While the app is running, open a second terminal and run:

    ollama pull gemma3:4b

A native Ollama installation uses its own model storage. This command reuses a native model if already present. The app can accept reports while the model downloads. Click Retry AI review for fallback cases. For staff sign-in use admin and the initial password in ~/Library/Application Support/CivicLensNative/config. View it privately:

    sed -n 's/^OFFICER_PASSWORD=//p' "$HOME/Library/Application Support/CivicLensNative/config"

The native database starts empty. Docker data remains in its existing volume. Optional migration: before starting the native app for the first time, run setup, then use a terminal in the original Docker project to write a dump to a private file:

    (umask 077 && docker compose exec -T db pg_dump -U civic -Fc civic > "$HOME/civiclens-transfer.dump")

In the new native project's terminal, restore into the freshly created, empty database:

    source scripts/native-env.sh
    "$PG_BIN/pg_restore" --exit-on-error --single-transaction -d civic "$HOME/civiclens-transfer.dump"

An imported staff table keeps its existing login passwords. Restore only into an empty database. Local PostgreSQL listens on a private Unix socket. To stop it after stopping the development session:

    source scripts/native-env.sh
    "$PG_BIN/pg_ctl" -D "$NATIVE_HOME/db" stop

The native server is for development in your Mac browser. The original Docker phone HTTPS launcher still targets the Docker deployment. Docker usage, capstone documentation and automated tests are included in the project.

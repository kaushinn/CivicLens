# Two-screen React demo

The Mac opens /municipal for sign-in and case management. The citizen phone link opens /citizen for capture, reporting and tracking. The phone listener only serves the citizen page, assets, report submission and public tracking. Staff APIs remain on the laptop listener.

Open the extracted CivicLens folder in VS Code. To use existing Docker reports, apply the enclosed Update Desktop project.command and open the original ~/Desktop/CivicLens instead. Keep Docker Desktop running for PostgreSQL. In the VS Code terminal run:

    bash scripts/setup-demo.sh
    bash scripts/run-demo.sh

Setup installs dependencies and switches the project's database to a loopback-only development port. It stops the project's older Docker app, worker and Ollama services. React builds, Flask, the citizen HTTPS server, the AI worker and Ollama then run as Mac processes. F5 with “CivicLens phone + Mac demo” also runs the demo after setup.

The Mac browser opens automatically. Sign in as admin with the project's original officer password. On the phone, open the exact Phone citizen portal address printed in Terminal. Use the same Wi-Fi as the Mac. The launcher reuses your previously trusted phone-test certificate when it is still valid for that LAN IP. If your phone does not trust it yet, install the public CivicLens-phone.cer shown in Terminal and enable certificate trust. No public hosting or API key is needed.

If the native Ollama installation does not have the model yet, run ollama pull gemma3:4b in another terminal while the demo is running. Stop the demo with Control+C.

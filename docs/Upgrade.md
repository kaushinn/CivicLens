# Demonstrating the CivicLens upgrade

Open your existing project in VS Code. Keep Docker Desktop running for PostgreSQL and start the demo with `bash scripts/run-demo.sh`. The Mac workspace uses localhost:8081/municipal. Open the HTTPS citizen address printed by the launcher on the same Wi-Fi. The configured native Ollama model is gemma3:4b.

## Citizen portal

Use Appearance to follow the system or select Light or Dark. Take or upload a photo and set the issue pin. After a photo is selected, the current form, image, capture location, issue pin and retry key are saved in the browser's IndexedDB. There is one current draft per browser and site address. Reopen File a report to resume. Existing uploads still require a map pin or place selection. Open the portal online once before an offline demonstration so its service worker can cache the app. Online tiles and place lookup depend on connectivity. When reconnected, press Submit. Only the server returns a tracking ID.

Select English or हिन्दी beside Dictate note. Review the transcript before sending. Browser and microphone permission determine voice availability. The browser may use its own online speech service. Typed notes always work.

Track this report on the submitting device to answer an optional impact question. The model can suggest a question during its review. A category question is available for reports without a note when the model gives none. The reply is labelled as the citizen's account and queues a new assessment. Other holders of the tracking ID can read public progress. Both the public tracking view and the municipal queue refresh around every four seconds while visible.

## Municipal workspace

- Choose Light or Dark in the top bar. Zoom the map out for grouped markers. Select a numbered marker to list its cases.
- Under Actions, inspect the suggested department and reasoning. Administrators can copy a valid suggestion into the assignment form and save it.
- Under Nearby reports, compare two images side by side. Candidates are restricted to the same category within seven days and about 150 metres. On supported Macs a background task indexes photos using Apple Vision feature prints. Gemma also extracts short visible features during review. When Apple Vision is unavailable, reports with these features are ranked by shared visual terms and their colour/shape descriptors. A candidate without comparable descriptors is ranked by distance. Compare with local AI asks Gemma to inspect both images. Confirm duplicate link is a separate staff decision.
- Under Actions, enter public-facing facts as short clauses separated by semicolons. Draft public update asks the local model to select suitable clauses. Only text from those clauses can appear in the generated draft. Use in public update copies the draft into the editable field. Save case update publishes it.
- At resolution, attach an optional public completion photo. Approve both images only if the original is also suitable for the public timeline. Officers can use the slider privately either way. The local worker compares completed repairs and records a private assessment. Reopening removes the published comparison. AI cannot close a case.
- Review, drafting and photo comparison share one local worker. When a case is marked pending, leave the demo terminal open. The impact fallback and manual workflow remain available if Ollama fails. Model output and visual ranking require officer review.

## Checks

Run the existing test launcher for the database-backed suite. The upgrade adds checks for private follow-up receipts, answer replay, department suggestions, candidate ranking, private AI jobs, draft content, explicit image publication and reopening. For a live demonstration verify phone microphone and camera permissions, trusted HTTPS, returning to a draft after a network interruption, and the quality of visual rankings with real staged photographs.

# Gmail connection

Install the optional connector with `uv sync --extra test --extra gmail`.

The owner-provided Desktop OAuth JSON is stored in `private_data/gmail/client_secret.json` with private permissions. Set `CAREERPILOT_GMAIL_DIR` to move this directory. Client JSON and tokens are ignored by Git and excluded from the Docker build.

Run these commands from the project directory:

```bash
.venv/bin/python -m careerpilot.gmail status
.venv/bin/python -m careerpilot.gmail connect
```

The connection command opens Google consent in the owner's browser. The owner signs in and grants read-only Gmail permission. A loopback callback with PKCE exchanges the authorization code; token material is stored privately. No password, token, or JSON contents should be pasted into chat. A client JSON alone is not a completed connection.

`GET /v1/connectors/gmail` returns sanitized local connection state and always reports live sending disabled. Reading status does not fetch mail or refresh credentials. The dashboard displays this state under Gmail connection.

The adapter can look for an exact RFC Message-ID in Sent, verify the header and SENT label, and return provider IDs. An absent message is unresolved evidence, never authorization to retry. Existing outbound records without an RFC Message-ID cannot be reconciled automatically.

This phase does not import personal mail into the demo database, enable live sending, or automatically resolve old outbound rows. The requested future first-touch limits are jobs 15/day and freelance 15/day. Those preferences do not activate a sending adapter. Full pipeline gates, queue accounting, and an owner-selected test send must be verified before activation.

To disconnect, remove this app's access in Google Account permissions and move the private token file out of the connector directory. Keep credentials out of standard exports and backups intended for sharing.

Reference: [Google Gmail Python quickstart](https://developers.google.com/workspace/gmail/api/quickstart/python).

## Google blocks access during testing

For `403 access_denied` stating the app is only available to developer-approved testers, open the same Google Cloud project used to create the Desktop client. Go to Google Auth Platform > Audience > Test users > Add users. Add the intended Gmail account and save. Keep publishing status Testing, then rerun the connect command. Do not publish the app merely to bypass the test-user requirement.

The project owner must sign in to Google Cloud to make this change. Possession of the downloaded client JSON does not grant Console administration.

# Desktop OAuth bootstrap

Register a Connected Desktop App in Onshape Developer settings. Name: Brainbox Onshape Tool. Primary format: com.brainboxemb.cad.onshape. Exact redirect URI: http://localhost:8765 (no additional path). Request read-document and read-profile permissions only. Do not send the Client Secret to chat or commit it.

Run the Windows artifact OnshapeLogin.exe from the CI run, or run `python oauth_login.py` with Python and Tk installed. Enter Client ID and Client Secret, click Sign in, authorize in the default browser, then return to the application. The local callback is bound to 127.0.0.1 and validates a random state value. Token exchange uses HTTPS and rejects redirects. With Remember grant selected, Windows DPAPI encrypts the client secret and rotating refresh token for the current Windows user in %LOCALAPPDATA%/BrainboxOnshape/oauth.dpapi. Refresh updates that file. Forget deletes the local grant but does not revoke authorization at Onshape.

## First private fetch

After review and private-repository conversion, use Copy access token and paste it into the repository Actions secret ONSHAPE_OAUTH_ACCESS_TOKEN. Start Fetch Onshape on MAIN with authentication=oauth. Access tokens normally expire after about an hour. Refresh locally and replace the secret for another run. Do not use clipboard synchronization for credentials; clipboard history can retain copied tokens. Revoke authorization in Onshape if exposure is suspected. No refresh token or client secret needs to be put into GitHub for this initial approach.

Unattended token rotation in Actions is deliberately not implemented. It needs a durable secure state store with atomic updates and serialized refresh; a static refresh-token secret alone is insufficient. Real Onshape authorization and the live fetch are acceptance steps, not results from synthetic CI.

The EXE is an unsigned development artifact, not a released installer. Review its source and build before entering credentials.

Source: https://onshape-public.github.io/docs/auth/oauth/

The repository credential contract is `ONSHAPE_OAUTH_ACCESS_TOKEN`. The fetch workflow maps it to the Dutchman-specific environment variable only at the engine boundary. Other Onshape API clients can reuse the same repository credential without depending on Dutchman naming.

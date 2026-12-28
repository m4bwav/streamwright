# Security

Report problems through a private GitHub security advisory on this repository.

streamwright creates one server folder and one logon task for the current user. After a Windows permission prompt it can also add one firewall rule (this program, private networks, local subnet) and one Tailscale serve address. The admin password is random and is stored in plain text in `login.txt` in the server folder, readable by the current user. Keep that folder out of shared and synced locations.

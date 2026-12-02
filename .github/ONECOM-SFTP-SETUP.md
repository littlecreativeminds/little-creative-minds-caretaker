# One.com SFTP deployment setup

The deployment workflow uses SFTP because this One.com web space exposes SSH/SFTP details and may not support FTP/FTPS.

## One-time setup

1. In the One.com Control Panel, open **SSH & SFTP** and turn on **Allow SSH & SFTP access**.
2. Click **Send** in the SSH/SFTP section. Use the email One.com sends to create a new SSH/SFTP password. This is separate from an FTP password.
3. In the GitHub repository, open **Settings → Secrets and variables → Actions**.
4. Under **Repository secrets**, create a secret named `SFTP_PASSWORD` and paste the new SSH/SFTP password. Never put the password in a workflow file or chat.
5. In the GitHub repository, open **Settings → Secrets and variables → Actions → Variables**.
6. Create a repository variable named `SFTP_REMOTE_DIR` with this exact One.com website folder:

   `/customers/6/7/2/cdix206me/webroots/c9c0399e/`

   One.com's Technical details page lists this same folder for the domain, its server hostname, and its www hostname.

The workflow already contains the SFTP host, username, and port shown in this account:
- Host: `ssh.cdix206me.service.one`
- Username: `cdix206me_ssh`
- Port: `22`

## Safety behavior

- Every deployment runs the Python safety tests first.
- Manual runs default to dry-run mode and do not upload files or test the SFTP connection.
- A normal push to `main` that changes `site/**` uploads the site files.
- The SFTP action is configured not to delete remote files.
- The workflow validates that the destination remains inside this account's One.com webroots directory.

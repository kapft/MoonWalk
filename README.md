MoonWalk

A personal workspace for Windows that brings together your tasks, notes, Spotify music and Gmail emails in a single window, with shortcuts to your favorite apps and websites.

Features
Tasks: add, check off, edit and delete your tasks. They are saved automatically.
Quick notes: a text area that saves itself.
Spotify: shows the album art, title, artist and progress of the current track, with Pause and Next buttons. Spotify must be open on your PC. No Premium account is required.
Gmail: shows emails from the last 7 days (sender name and subject). Unread emails have a blue dot. Click an email to reply directly from the app.
Shortcuts: add installed applications, files or websites, with a custom rounded icon. Right-click a shortcut to remove it.
Themes: light grey, midnight blue, very light grey and Modern (black with a white outline). Each theme has a preview in the settings.
Languages: French and English, switchable in the settings.
Auto-start: option to launch the application when Windows starts.
Requirements
Windows 10 or 11
Python 3.12 (recommended, for winsdk compatibility)
A Google account (for Gmail)
Installation
Clone the repository or download it.
Install the dependencies:
py -3.12 -m pip install -r requirements.txt
py -3.12 -m pip install winsdk
Set up Gmail access:
Create a project in the Google Cloud Console.
Enable the Gmail API.
Configure the OAuth consent screen (type External) and add your Gmail address as a test user.
Create an OAuth client ID of type Desktop app, download the JSON file and rename it credentials.json.
Place credentials.json next to app.py.
Launch the application:
py -3.12 app.py

On first launch, click Connect Gmail and grant access.

Project structure
MoonWalk/
├── app.py              # Full application
├── requirements.txt    # Python dependencies
├── icon.ico            # Application icon (optional)
└── credentials.json    # Google credentials (never publish)
Security and privacy
Never publish credentials.json or token.json. They give access to your Google account. Add them to a .gitignore file.
Data (tasks, notes, Gmail token) is stored locally in %APPDATA%\MonEspace. Nothing is sent elsewhere.
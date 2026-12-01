# 🌙 MoonWalk

**Your workspace. Your rhythm. Your everyday life.**

MoonWalk is a modern personal workspace for Windows that brings your tasks, notes, music, emails, and favorite applications together in one clean and customizable interface.

Designed to simplify your digital life, MoonWalk helps you stay organized, focused, and connected without constantly switching between applications.

---

## ✨ Features

### ✅ Task Manager

Keep your daily responsibilities organized.

- Create, edit, and delete tasks.
- Mark tasks as completed.
- Automatic saving.
- Simple and intuitive task management.
- Access your tasks directly from your personal dashboard.

### 📝 Quick Notes

Capture ideas, reminders, and important information instantly.

- Dedicated personal notepad.
- Automatic saving.
- Quick access to your notes.
- No need to open a separate application.

### 🎵 Spotify Integration

Enjoy your favorite music while staying productive.

- Live album artwork.
- Current track title and artist.
- Playback progress.
- Pause and resume playback.
- Skip to the next track.
- No Spotify Premium subscription required.

Spotify must be running on your computer for music integration to work.

### 📧 Gmail Integration

Stay connected without leaving your workspace.

- View emails received during the last seven days.
- Display sender names and email subjects.
- Identify unread messages with a blue indicator.
- Open and reply to emails directly from MoonWalk.
- Google OAuth authentication.

A Google account and Gmail API configuration are required.

### 🚀 Smart Shortcuts

Your favorite applications and websites, always within reach.

- Add installed Windows applications.
- Create shortcuts to local files.
- Add your favorite websites.
- Customize shortcut icons.
- Modern rounded icon design.
- Remove shortcuts through the right-click menu.

### 🎨 Personalization

Make your workspace reflect your personality.

| Theme | Style |
|---|---|
| Light Grey | Clean and balanced |
| Midnight Blue | Deep and relaxing |
| Very Light Grey | Bright and minimal |
| Modern | Elegant black with white outlines |

Each theme includes a visual preview in the settings.

### 🌍 Multilingual Interface

MoonWalk supports:

- 🇬🇧 English
- 🇫🇷 Français

Switch between languages directly from the settings.

### ⚡ Windows Integration

- Optional automatic startup with Windows.
- Local application shortcuts.
- Windows media playback integration.
- Persistent personal workspace settings.

---

## 💻 System Requirements

| Component | Requirement |
|---|---|
| Operating system | Windows 10 or Windows 11 |
| Python | Python 3.12 recommended |
| Spotify | Desktop application for music integration |
| Google account | Required for Gmail integration |
| Internet connection | Required for online services |

Python 3.12 is recommended for compatibility with the Windows SDK library used by MoonWalk.

---

## 📥 Installation

### 1. Download MoonWalk

Clone this repository or download it as a ZIP archive.

Open a terminal inside the MoonWalk project directory.

### 2. Install dependencies

```powershell
py -3.12 -m pip install -r requirements.txt
```

Install the Windows SDK dependency:

```powershell
py -3.12 -m pip install winsdk
```

### 3. Configure Gmail (optional)

To enable Gmail integration:

1. Open the [Google Cloud Console](https://console.cloud.google.com/).
2. Create a new Google Cloud project.
3. Enable the Gmail API.
4. Configure the OAuth consent screen.
5. Select the External application type.
6. Add your Gmail address as a test user.
7. Create an OAuth client ID using the Desktop application type.
8. Download the JSON credentials file.
9. Rename it to `credentials.json`.
10. Place it next to `app.py`.

Never share or publicly upload your credentials or authentication tokens.

### 4. Launch MoonWalk

```powershell
py -3.12 app.py
```

For Gmail integration, click **Connect Gmail** and authorize access using your Google account.

---

## 📂 Project Structure

```text
MoonWalk/
├── app.py
├── requirements.txt
├── icon.ico
├── credentials.json
├── .gitignore
└── README.md
```

| File | Description |
|---|---|
| `app.py` | Main application and graphical interface |
| `requirements.txt` | Python dependencies |
| `icon.ico` | Optional application icon |
| `credentials.json` | Private Google OAuth configuration |
| `.gitignore` | Git exclusion rules |
| `README.md` | Project documentation |

---

## 💾 Local Data Storage

MoonWalk stores personal workspace data locally.

```text
%APPDATA%\MonEspace
```

This includes application data such as tasks, notes, and Gmail authentication tokens.

Your workspace data remains on your computer. Internet access is used when interacting with online services such as Gmail.

---

## 🔒 Privacy & Security

MoonWalk is designed around local data storage and user-controlled integrations.

- Tasks and notes are stored locally.
- Gmail access requires explicit Google authorization.
- Spotify integration uses Windows media controls.
- No Spotify Premium subscription is required.
- Authentication credentials must remain private.

Add the following entries to your `.gitignore` file:

```gitignore
credentials.json
token.json
__pycache__/
*.pyc
.env
```

Never publish OAuth credentials or authentication tokens.

If an authentication token is accidentally exposed, revoke the application's access through your Google account security settings.

---

## 🔧 Troubleshooting

### Spotify information is not displayed

- Make sure Spotify is running.
- Start playing a track.
- Verify that the Windows SDK dependency is installed.
- Restart MoonWalk if necessary.

### Gmail connection fails

- Verify that the Gmail API is enabled.
- Check that `credentials.json` is located next to `app.py`.
- Make sure your Google account is authorized as a test user.
- Complete the Google authorization process.

### The application does not start

Verify that Python 3.12 is installed:

```powershell
py -3.12 --version
```

Reinstall the required dependencies:

```powershell
py -3.12 -m pip install -r requirements.txt
py -3.12 -m pip install winsdk
```

---

## 🗺️ Roadmap

Potential future improvements:

- [ ] Integrated calendar
- [ ] Task reminders and notifications
- [ ] Task priorities and categories
- [ ] Pomodoro focus timer
- [ ] Customizable dashboard widgets
- [ ] Additional color themes
- [ ] Additional languages
- [ ] Drag-and-drop workspace customization
- [ ] Data backup and restoration
- [ ] System tray integration
- [ ] Standalone Windows executable
- [ ] Dedicated Windows installer

---

## 🐛 Bug Reports & Feedback

Found a bug or have an idea for MoonWalk?

Open an issue in this repository.

When reporting a problem, please include:

- Windows version
- Python version
- Description of the issue
- Steps to reproduce the problem
- Relevant screenshots or error messages

Remove any personal information, emails, credentials, or authentication tokens before sharing screenshots and logs.

---

## 🤝 Third-Party Credits

MoonWalk integrates technologies and services from the Python community, Microsoft Windows, Google Gmail, and Spotify.

All third-party services and libraries remain subject to their respective terms and licenses.

MoonWalk is an independent project and is not affiliated with Spotify, Google, or Microsoft.

---

## 📜 License

Usage and distribution are subject to the license provided by the project developer.

---

## 🌙 About MoonWalk

MoonWalk was created with a simple vision: make everyday digital life more organized, accessible, and enjoyable.

Less switching. Less clutter. More focus.

One workspace. Everything you need.

---

⭐ If you enjoy MoonWalk, consider starring this repository and sharing it with your friends.

**MoonWalk — Everything in your orbit.**

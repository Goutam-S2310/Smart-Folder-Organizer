# Smart Folder Organizer

A Python desktop automation tool that cleans a messy folder by detecting file types,
creating category folders, optionally organizing files by year/month, detecting
duplicates, renaming conflicts, logging changes, and undoing the last batch.

## Features

- Automatic folder creation
- File-type detection by extension
- Organize by modified date
- SHA-256 duplicate detection
- Conflict-safe renaming: `file (1).pdf`, `file (2).pdf`, etc.
- Persistent activity log
- Undo last organization operation
- Simple Tkinter GUI
- No third-party Python packages required

## Folder structure example

Before:

```text
Downloads/
├── photo.jpg
├── report.pdf
├── song.mp3
├── project.py
└── video.mp4
```

After:

```text
Downloads/
├── Images/
│   └── 2026/
│       └── 08-August/
│           └── photo.jpg
├── Documents/
│   └── 2026/
│       └── 08-August/
│           └── report.pdf
├── Audio/
│   └── 2026/
│       └── 08-August/
│           └── song.mp3
├── Code/
│   └── 2026/
│       └── 08-August/
│           └── project.py
└── Videos/
    └── 2026/
        └── 08-August/
            └── video.mp4
```

## Run

Python 3.10+ is recommended.

```bash
python folder_organizer.py
```

Tkinter is included with most standard Python installations.

## Safety behavior

- The app only processes files directly inside the selected directory.
- Existing folders are not recursively reorganized.
- Files with unknown extensions go to `Others`.
- A duplicate is skipped when the destination has the same size and SHA-256 hash.
- Name conflicts are resolved without overwriting existing files.
- Undo restores the last batch based on its recorded move history.

## Logs

The activity log and undo history are stored in:

```text
Windows: %USERPROFILE%\.smart_folder_organizer\
macOS/Linux: ~/.smart_folder_organizer/
```

The log file is `activity.log`; history is stored in `history.json`.


import os
import json
import shutil
import hashlib
import logging
from pathlib import Path
from datetime import datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

APP_DIR = Path.home() / ".smart_folder_organizer"
APP_DIR.mkdir(exist_ok=True)
LOG_FILE = APP_DIR / "activity.log"
HISTORY_FILE = APP_DIR / "history.json"

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s | %(message)s",
)

CATEGORIES = {
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg", ".ico", ".tiff"},
    "Videos": {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm", ".m4v"},
    "Audio": {".mp3", ".wav", ".aac", ".flac", ".ogg", ".m4a", ".wma"},
    "Documents": {".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt", ".pages"},
    "Spreadsheets": {".xls", ".xlsx", ".csv", ".ods"},
    "Presentations": {".ppt", ".pptx", ".odp", ".key"},
    "Archives": {".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz"},
    "Code": {".py", ".js", ".ts", ".java", ".c", ".cpp", ".h", ".hpp", ".cs", ".php", ".html", ".css", ".sql", ".json", ".xml", ".yml", ".yaml", ".sh", ".bat"},
    "Executables": {".exe", ".msi", ".apk", ".deb", ".rpm", ".appimage"},
    "Fonts": {".ttf", ".otf", ".woff", ".woff2"},
}

def category_for(path: Path) -> str:
    ext = path.suffix.lower()
    for category, extensions in CATEGORIES.items():
        if ext in extensions:
            return category
    return "Others"

def file_hash(path: Path, chunk_size=1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()

def unique_destination(destination: Path) -> Path:
    if not destination.exists():
        return destination
    stem, suffix = destination.stem, destination.suffix
    counter = 1
    while True:
        candidate = destination.with_name(f"{stem} ({counter}){suffix}")
        if not candidate.exists():
            return candidate
        counter += 1

def load_history():
    if not HISTORY_FILE.exists():
        return []
    try:
        return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    except Exception:
        return []

def save_history(history):
    HISTORY_FILE.write_text(json.dumps(history, indent=2), encoding="utf-8")

def organize(source: Path, organize_by_date=False, detect_duplicates=True):
    source = source.resolve()
    if not source.is_dir():
        raise ValueError("Selected path is not a directory.")

    operations = []
    stats = {"moved": 0, "duplicates": 0, "renamed": 0, "skipped": 0}

    # Only organize files directly inside the selected directory.
    files = [p for p in source.iterdir() if p.is_file() and p.name != LOG_FILE.name]

    for file_path in files:
        category = category_for(file_path)
        target_dir = source / category

        if organize_by_date:
            modified = datetime.fromtimestamp(file_path.stat().st_mtime)
            target_dir = target_dir / str(modified.year) / modified.strftime("%m-%B")

        target_dir.mkdir(parents=True, exist_ok=True)
        destination = target_dir / file_path.name

        # Duplicate detection: compare with same-name target first, then hashes of files
        # in the target directory when sizes match.
        if detect_duplicates and destination.exists():
            try:
                if file_path.stat().st_size == destination.stat().st_size:
                    if file_hash(file_path) == file_hash(destination):
                        stats["duplicates"] += 1
                        logging.info("DUPLICATE | %s | existing=%s", file_path, destination)
                        continue
            except (OSError, PermissionError):
                pass

        final_destination = unique_destination(destination)
        if final_destination.name != destination.name:
            stats["renamed"] += 1

        try:
            shutil.move(str(file_path), str(final_destination))
            operations.append({
                "source": str(file_path),
                "destination": str(final_destination),
            })
            stats["moved"] += 1
            logging.info("MOVED | %s -> %s", file_path, final_destination)
        except (OSError, PermissionError) as exc:
            stats["skipped"] += 1
            logging.error("FAILED | %s | %s", file_path, exc)

    history = load_history()
    history.append({
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "operations": operations,
    })
    save_history(history[-20:])
    return stats, operations

def undo_last():
    history = load_history()
    if not history:
        return 0, "No operation to undo."

    last = history[-1]
    restored = 0
    errors = 0

    for op in reversed(last.get("operations", [])):
        src = Path(op["destination"])
        dst = Path(op["source"])
        try:
            if not src.exists():
                errors += 1
                logging.error("UNDO FAILED | missing=%s", src)
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            if dst.exists():
                dst = unique_destination(dst)
            shutil.move(str(src), str(dst))
            restored += 1
            logging.info("UNDO | %s -> %s", src, dst)
        except (OSError, PermissionError) as exc:
            errors += 1
            logging.error("UNDO FAILED | %s | %s", src, exc)

    history.pop()
    save_history(history)
    return restored, f"Restored {restored} file(s); {errors} failed."

class OrganizerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Smart Folder Organizer")
        self.geometry("760x560")
        self.minsize(680, 500)
        self.source_var = tk.StringVar()
        self.date_var = tk.BooleanVar(value=True)
        self.duplicate_var = tk.BooleanVar(value=True)
        self.status_var = tk.StringVar(value="Choose a folder to begin.")

        self._build_ui()

    def _build_ui(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        main = ttk.Frame(self, padding=20)
        main.pack(fill="both", expand=True)

        ttk.Label(main, text="Smart Folder Organizer", font=("Segoe UI", 22, "bold")).pack(anchor="w")
        ttk.Label(main, text="Automatically sort files by type, date and duplicates.",
                  font=("Segoe UI", 10)).pack(anchor="w", pady=(0, 20))

        folder_frame = ttk.LabelFrame(main, text="Selected Folder", padding=12)
        folder_frame.pack(fill="x")

        ttk.Entry(folder_frame, textvariable=self.source_var).pack(side="left", fill="x", expand=True)
        ttk.Button(folder_frame, text="Browse", command=self.browse).pack(side="left", padx=(10, 0))

        options = ttk.LabelFrame(main, text="Organization Options", padding=12)
        options.pack(fill="x", pady=15)

        ttk.Checkbutton(options, text="Organize by year/month",
                        variable=self.date_var).pack(anchor="w")
        ttk.Checkbutton(options, text="Detect duplicate files using SHA-256",
                        variable=self.duplicate_var).pack(anchor="w", pady=(7, 0))

        actions = ttk.Frame(main)
        actions.pack(fill="x", pady=(0, 15))
        ttk.Button(actions, text="ORGANIZE FILES", command=self.run_organizer).pack(
            side="left", ipadx=15, ipady=5)
        ttk.Button(actions, text="UNDO LAST OPERATION", command=self.undo).pack(
            side="left", padx=10, ipadx=10, ipady=5)
        ttk.Button(actions, text="Open Activity Log", command=self.open_log).pack(
            side="right", ipady=5)

        result = ttk.LabelFrame(main, text="Activity", padding=10)
        result.pack(fill="both", expand=True)

        self.output = tk.Text(result, wrap="word", font=("Consolas", 10), state="disabled")
        self.output.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(result, orient="vertical", command=self.output.yview)
        scrollbar.pack(side="right", fill="y")
        self.output.configure(yscrollcommand=scrollbar.set)

        ttk.Label(main, textvariable=self.status_var).pack(anchor="w", pady=(10, 0))

    def browse(self):
        folder = filedialog.askdirectory(title="Select folder to organize")
        if folder:
            self.source_var.set(folder)
            self.status_var.set(f"Selected: {folder}")

    def write_output(self, text):
        self.output.configure(state="normal")
        self.output.insert("end", text + "\n")
        self.output.see("end")
        self.output.configure(state="disabled")

    def run_organizer(self):
        raw = self.source_var.get().strip()
        if not raw:
            messagebox.showwarning("Folder required", "Please select a folder first.")
            return

        source = Path(raw).expanduser()
        if not source.is_dir():
            messagebox.showerror("Invalid folder", "The selected path is not a valid directory.")
            return

        if not messagebox.askyesno(
            "Confirm",
            "Files directly inside this folder will be moved into category folders.\n\nContinue?"
        ):
            return

        try:
            stats, operations = organize(
                source,
                organize_by_date=self.date_var.get(),
                detect_duplicates=self.duplicate_var.get(),
            )
            self.write_output(
                f"[{datetime.now():%H:%M:%S}] Organization complete\n"
                f"Moved: {stats['moved']} | Renamed: {stats['renamed']} | "
                f"Duplicates skipped: {stats['duplicates']} | Failed: {stats['skipped']}"
            )
            for op in operations:
                self.write_output(f"  ✓ {Path(op['source']).name} → {op['destination']}")
            self.status_var.set("Organization completed. Use Undo to reverse the last batch.")
        except Exception as exc:
            logging.exception("ORGANIZE ERROR")
            messagebox.showerror("Error", str(exc))

    def undo(self):
        restored, message = undo_last()
        self.write_output(f"[{datetime.now():%H:%M:%S}] UNDO: {message}")
        self.status_var.set(message)
        if restored:
            messagebox.showinfo("Undo complete", message)
        else:
            messagebox.showwarning("Undo", message)

    def open_log(self):
        if not LOG_FILE.exists():
            LOG_FILE.touch()
        try:
            os.startfile(LOG_FILE)
        except AttributeError:
            messagebox.showinfo("Activity Log", LOG_FILE.read_text(encoding="utf-8")[-5000:])
        except OSError:
            messagebox.showinfo("Activity Log", f"Log file:\n{LOG_FILE}")

if __name__ == "__main__":
    OrganizerApp().mainloop()

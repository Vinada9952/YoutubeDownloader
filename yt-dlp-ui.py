# pip install pillow customtkinter yt-dlp

import os
import platform
import subprocess
import threading
from pathlib import Path
import tkinter as tk
import tkinter.filedialog as fd
import customtkinter as ctk
from PIL import Image
from yt_dlp import YoutubeDL

# Répertoire par défaut
OUT = Path.home() / "Videos" / "yt-dlp"
OUT.mkdir(parents=True, exist_ok=True)

# Extensions vidéo et images prises en compte
VIDEO_EXTS = {".mp4", ".mkv", ".webm", ".avi", ".mov"}
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


class DownloadDialog(ctk.CTkToplevel):
    """Fenêtre modale pour ajouter un nouveau téléchargement."""

    def __init__(self, parent, default_dir, on_complete_callback):
        super().__init__(parent)
        self.title("Ajouter une vidéo")
        self.geometry("500x320")
        self.transient(parent)
        self.grab_set()

        self.on_complete_callback = on_complete_callback

        # URL
        ctk.CTkLabel(self, text="URL de la vidéo :").pack(pady=(10, 0))
        self.url_entry = ctk.CTkEntry(self, width=450)
        self.url_entry.pack(pady=5)

        # Qualité
        ctk.CTkLabel(self, text="Qualité :").pack(pady=(5, 0))
        self.qual_combo = ctk.CTkComboBox(
            self, values=["best", "1080", "720", "480"]
        )
        self.qual_combo.set("best")
        self.qual_combo.pack(pady=5)

        # Dossier de destination
        frame_dir = ctk.CTkFrame(self, fg_color="transparent")
        frame_dir.pack(pady=5)
        self.dir_entry = ctk.CTkEntry(frame_dir, width=350)
        self.dir_entry.insert(0, str(default_dir))
        self.dir_entry.pack(side="left", padx=5)
        ctk.CTkButton(
            frame_dir, text="Parcourir", width=80, command=self.pick_dir
        ).pack(side="left")

        # Barre de progression et logs
        self.pb = ctk.CTkProgressBar(self, width=450)
        self.pb.pack(pady=10)
        self.pb.set(0)

        self.log_label = ctk.CTkLabel(
            self, text="", text_color="gray", font=("Arial", 11)
        )
        self.log_label.pack()

        # Bouton Télécharger
        self.btn_download = ctk.CTkButton(
            self, text="Lancer le téléchargement", command=self.start_download
        )
        self.btn_download.pack(pady=10)

    def pick_dir(self):
        d = fd.askdirectory(initialdir=self.dir_entry.get())
        if d:
            self.dir_entry.delete(0, "end")
            self.dir_entry.insert(0, d)

    def hook(self, d):
        if d["status"] == "downloading":
            total = (
                d.get("total_bytes") or d.get("total_bytes_estimate") or 1
            )
            downloaded = d.get("downloaded_bytes", 0)
            self.pb.set(downloaded / total)
            self.log_label.configure(
                text=f"Téléchargement en cours... {int((downloaded/total)*100)}%"
            )
        elif d["status"] == "finished":
            self.pb.set(1.0)
            self.log_label.configure(
                text="Traitement/Fusion des fichiers terminé !"
            )

    def start_download(self):
        url = self.url_entry.get().strip()
        if not url:
            self.log_label.configure(
                text="Veuillez entrer une URL valide.", text_color="red"
            )
            return

        self.btn_download.configure(state="disabled")
        threading.Thread(target=self.run_download, daemon=True).start()

    def run_download(self):
        out_dir = self.dir_entry.get()
        Path(out_dir).mkdir(parents=True, exist_ok=True)
        q = self.qual_combo.get()

        fmt = (
            "bestvideo+bestaudio/best"
            if q == "best"
            else f"bestvideo[height<={q}]+bestaudio/best[height<={q}]"
        )

        opts = {
            "format": fmt,
            "outtmpl": os.path.join(out_dir, "%(uploader)s - %(title)s.%(ext)s"),
            "progress_hooks": [self.hook],
            "merge_output_format": "mp4",
            "writethumbnail": True,
        }

        try:
            with YoutubeDL(opts) as ydl:
                ydl.download([self.url_entry.get()])
            self.log_label.configure(
                text="Téléchargement réussi !", text_color="green"
            )
            self.after(1000, self.finish)
        except Exception as e:
            self.log_label.configure(text=f"Erreur : {e}", text_color="red")
            self.btn_download.configure(state="normal")

    def finish(self):
        self.on_complete_callback()
        self.destroy()


class App(ctk.CTk):

    def __init__(self):
        super().__init__()
        self.title("Médiathèque - yt-dlp")
        self.geometry("800x550")

        self.current_dir = OUT
        self.image_references = []

        # En-tête / Barre d'outils
        top_frame = ctk.CTkFrame(self)
        top_frame.pack(fill="x", padx=10, pady=10)

        ctk.CTkButton(
            top_frame,
            text="+ Ajouter une vidéo",
            command=self.open_add_dialog,
            fg_color="#2ba640",
            hover_color="#218233",
        ).pack(side="left", padx=5)

        ctk.CTkButton(
            top_frame, text="Changer de dossier", command=self.change_folder
        ).pack(side="left", padx=5)

        self.lbl_path = ctk.CTkLabel(
            top_frame,
            text=str(self.current_dir),
            text_color="gray",
            anchor="w",
        )
        self.lbl_path.pack(side="right", padx=10, fill="x", expand=True)

        # Zone de liste scrollable
        self.scroll_frame = ctk.CTkScrollableFrame(self)
        self.scroll_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # Menu contextuel (Clic droit)
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(
            label="Visionner (VLC)", command=self.open_selected_file
        )
        self.context_menu.add_command(
            label="Ouvrir le répertoire", command=self.open_folder_in_explorer
        )
        self.context_menu.add_separator()
        self.context_menu.add_command(
            label="Supprimer", command=self.delete_selected_file
        )

        self.selected_filepath = None

        # Chargement initial
        self.refresh_video_list()

    def refresh_video_list(self):
        """Recharge la liste des vidéos sous forme de cartes d'information."""
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()

        self.image_references.clear()

        files = [
            f
            for f in self.current_dir.iterdir()
            if f.is_file() and f.suffix.lower() in VIDEO_EXTS
        ]

        if not files:
            ctk.CTkLabel(
                self.scroll_frame,
                text="Aucune vidéo trouvée dans ce répertoire.",
                text_color="gray",
            ).pack(pady=20)
            return

        for filepath in files:
            self.create_video_card(filepath)

    def find_thumbnail(self, video_path: Path):
        """Recherche s'il existe une image du même nom à côté de la vidéo."""
        for ext in IMAGE_EXTS:
            thumb_path = video_path.with_suffix(ext)
            if thumb_path.exists():
                return thumb_path
        return None

    def create_video_card(self, filepath: Path):
        """Crée une carte visuelle complète pour chaque vidéo."""
        uploader = "Chaîne inconnue"
        title = filepath.stem

        if " - " in filepath.stem:
            parts = filepath.stem.split(" - ", 1)
            uploader = parts[0]
            title = parts[1]

        card = ctk.CTkFrame(self.scroll_frame, fg_color="#2b2b2b", corner_radius=8)
        card.pack(fill="x", pady=4, padx=5)

        thumb_path = self.find_thumbnail(filepath)
        if thumb_path:
            try:
                pil_img = Image.open(thumb_path)
            except Exception:
                pil_img = Image.new("RGB", (120, 68), color="#1f1f1f")
        else:
            pil_img = Image.new("RGB", (120, 68), color="#1f1f1f")

        ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(120, 68))
        self.image_references.append(ctk_img)

        img_label = ctk.CTkLabel(card, image=ctk_img, text="")
        img_label.pack(side="left", padx=8, pady=6)

        info_frame = ctk.CTkFrame(card, fg_color="transparent")
        info_frame.pack(side="left", fill="both", expand=True, padx=5, pady=6)

        lbl_title = ctk.CTkLabel(
            info_frame,
            text=title,
            font=("Arial", 13, "bold"),
            anchor="w",
        )
        lbl_title.pack(fill="x")

        lbl_uploader = ctk.CTkLabel(
            info_frame,
            text=f"👤 {uploader}",
            font=("Arial", 11),
            text_color="#a0a0a0",
            anchor="w",
        )
        lbl_uploader.pack(fill="x")

        widgets_to_bind = [card, img_label, info_frame, lbl_title, lbl_uploader]
        for w in widgets_to_bind:
            w.bind("<Button-1>", lambda event, p=filepath: self.play_video(p))
            w.bind("<Button-3>", lambda event, p=filepath: self.show_context_menu(event, p))
            w.bind("<Button-2>", lambda event, p=filepath: self.show_context_menu(event, p))

    def play_video(self, filepath: Path):
        """Ouvre le fichier vidéo spécifiquement avec VLC Media Player."""
        if not filepath.exists():
            return

        system = platform.system()
        try:
            if system == "Darwin":  # macOS
                subprocess.run(["open", "-a", "VLC", str(filepath)])
            elif system == "Windows":
                vlc_path = r"C:\Program Files\VideoLAN\VLC\vlc.exe"
                if os.path.exists(vlc_path):
                    subprocess.Popen([vlc_path, str(filepath)])
                else:
                    subprocess.Popen(["vlc", str(filepath)])
            else:  # Linux
                subprocess.Popen(["vlc", str(filepath)])
        except Exception as e:
            print(f"Erreur lors de l'ouverture avec VLC : {e}")

    def show_context_menu(self, event, filepath: Path):
        self.selected_filepath = filepath
        self.context_menu.post(event.x_root, event.y_root)

    def open_selected_file(self):
        if self.selected_filepath:
            self.play_video(self.selected_filepath)

    def open_folder_in_explorer(self):
        folder = (
            self.selected_filepath.parent
            if self.selected_filepath
            else self.current_dir
        )
        if platform.system() == "Windows":
            os.startfile(folder)
        elif platform.system() == "Darwin":
            subprocess.run(["open", str(folder)])
        else:
            subprocess.run(["xdg-open", str(folder)])

    def delete_selected_file(self):
        if self.selected_filepath and self.selected_filepath.exists():
            try:
                self.selected_filepath.unlink()

                thumb_path = self.find_thumbnail(self.selected_filepath)
                if thumb_path and thumb_path.exists():
                    thumb_path.unlink()

                self.refresh_video_list()
            except Exception as e:
                print(f"Erreur lors de la suppression : {e}")

    def change_folder(self):
        d = fd.askdirectory(initialdir=str(self.current_dir))
        if d:
            self.current_dir = Path(d)
            self.lbl_path.configure(text=str(self.current_dir))
            self.refresh_video_list()

    def open_add_dialog(self):
        DownloadDialog(
            self,
            default_dir=self.current_dir,
            on_complete_callback=self.refresh_video_list,
        )


if __name__ == "__main__":
    App().mainloop()
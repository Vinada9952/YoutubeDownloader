from pytubefix import YouTube
import os

def progress_bar(stream, chunk, bytes_remaining):
    total_size = stream.filesize
    bytes_downloaded = total_size - bytes_remaining
    percent = int(bytes_downloaded / total_size * 100)
    bar = ('█' * (percent)).ljust(100)
    print( f"Téléchargement : |{bar}| {percent} %", end='\r' )
    if percent == 100:
        print()  # Saut de ligne à la fin

url = input("Video URL : ")
vid = YouTube(url, on_progress_callback=progress_bar)
path = os.path.join("C:", "Users", os.getlogin(), "Downloads")

stream = vid.streams.get_highest_resolution()
print(f"Téléchargement de la vidéo : {vid.title}")
stream.download(filename=vid.title + ".mp4", output_path=path)
print("Téléchargement terminé dans", path)
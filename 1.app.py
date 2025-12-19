from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
import yt_dlp
import os
import tempfile
from typing import Optional

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class Downloader:
    def __init__(self):
        self.opts = {'quiet': True, 'no_warnings': True}
    
    def get_info(self, url: str):
        try:
            with yt_dlp.YoutubeDL(self.opts) as ydl:
                info = ydl.extract_info(url, download=False)
                formats = []
                for f in info.get('formats', []):
                    if f.get('ext'):
                        formats.append({
                            'format_id': f.get('format_id'),
                            'ext': f.get('ext'),
                            'resolution': f.get('resolution', 'N/A'),
                            'filesize': f.get('filesize'),
                        })
                return {
                    'title': info.get('title'),
                    'duration': info.get('duration'),
                    'thumbnail': info.get('thumbnail'),
                    'formats': formats,
                }
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))
    
    def download(self, url: str, format_id: Optional[str] = None):
        temp_dir = tempfile.mkdtemp()
        opts = self.opts.copy()
        opts['outtmpl'] = os.path.join(temp_dir, '%(title)s.%(ext)s')
        opts['format'] = format_id if format_id else 'best'
        
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=True)
                files = os.listdir(temp_dir)
                if files:
                    filepath = os.path.join(temp_dir, files[0])
                    
                    def generator():
                        with open(filepath, 'rb') as f:
                            while chunk := f.read(8192):
                                yield chunk
                        os.remove(filepath)
                        os.rmdir(temp_dir)
                    
                    return StreamingResponse(
                        generator(),
                        headers={'Content-Disposition': f'attachment; filename="{files[0]}"'}
                    )
                raise HTTPException(status_code=500, detail="Download failed")
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

downloader = Downloader()

@app.get("/")
def home():
    return {"message": "Video Downloader API", "docs": "/docs"}

@app.get("/info")
def info(url: str = Query(...)):
    return downloader.get_info(url)

@app.get("/download")
def download(url: str = Query(...), format: Optional[str] = None):
    return downloader.download(url, format)
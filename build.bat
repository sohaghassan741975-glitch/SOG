@echo off
python -m pip install -r requirements.txt || exit /b 1
python -c "import imageio_ffmpeg,deno,shutil; shutil.copy(imageio_ffmpeg.get_ffmpeg_exe(),'ffmpeg.exe'); shutil.copy(deno.find_deno_bin(),'deno.exe')" || exit /b 1
python -m PyInstaller --noconfirm --windowed --name ClipGenius --add-binary "ffmpeg.exe;." --add-binary "deno.exe;." --collect-all faster_whisper --collect-all ctranslate2 --collect-all yt_dlp --collect-all yt_dlp_ejs app.py || exit /b 1
"%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" installer.iss

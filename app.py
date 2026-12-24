import sys, os, json
from PySide6.QtCore import Qt, QThread, Signal, QUrl
from PySide6.QtWidgets import *
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget
import core

class Job(QThread):
    done, fail, progress = Signal(object), Signal(str), Signal(int)
    def __init__(self, fn): super().__init__(); self.fn = fn
    def run(self):
        try: self.done.emit(self.fn(self.progress.emit))
        except Exception as e: self.fail.emit(str(e))

class App(QWidget):
    def __init__(self):
        super().__init__(); self.setWindowTitle("ClipGenius AI PRO"); self.resize(1100, 720)
        self.video, self.segs, self.clips, self.job = "", [], [], None
        root = QVBoxLayout(self)
        def row(*w):
            h = QHBoxLayout(); [h.addWidget(x) for x in w]; root.addLayout(h)
        def btn(t, f):
            b = QPushButton(t); b.clicked.connect(f); return b
        self.url = QLineEdit(placeholderText="YouTube URL")
        self.rights = QCheckBox("I own this video or have permission")
        row(self.url, self.rights, btn("Download", self.get_url), btn("Open file", self.open_file))
        self.lang = QComboBox()
        for t, v in (("Auto", None), ("Bangla", "bn"), ("English", "en")): self.lang.addItem(t, v)
        self.task = QComboBox(); self.task.addItem("Original language", "transcribe"); self.task.addItem("Translate to English", "translate")
        self.size = QComboBox(); self.size.addItems(["small", "medium", "large-v3", "base"])
        row(self.lang, self.task, self.size, btn("Find clips", self.analyze), btn("Open project", self.load), btn("Save project", self.save))
        self.list = QListWidget(); self.view = QVideoWidget(); self.view.setMinimumWidth(420)
        row(self.list, self.view)
        self.player = QMediaPlayer(); self.audio = QAudioOutput()
        self.player.setAudioOutput(self.audio); self.player.setVideoOutput(self.view)
        self.seek = QSlider(Qt.Horizontal); self.seek.sliderMoved.connect(self.player.setPosition)
        self.player.durationChanged.connect(lambda d: self.seek.setRange(0, d))
        self.player.positionChanged.connect(self.tick)
        row(btn("Play / Pause", self.toggle), self.seek)
        self.start, self.end = QDoubleSpinBox(maximum=1e6, prefix="Start "), QDoubleSpinBox(maximum=1e6, prefix="End ")
        self.cap, self.anim, self.vert = QCheckBox("Captions"), QCheckBox("Animated"), QCheckBox("Vertical 9:16")
        for c in (self.cap, self.anim, self.vert): c.setChecked(True)
        row(self.start, self.end, btn("Apply times", self.apply), self.cap, self.anim, self.vert, btn("Export checked", self.export))
        self.bar = QProgressBar(); self.status = QLabel("Ready"); row(self.bar, self.status)
        self.list.currentRowChanged.connect(self.pick)

    def busy(self, msg, fn, done):
        if self.job and self.job.isRunning(): return self.status.setText("Please wait…")
        self.status.setText(msg); self.bar.setRange(0, 0)
        self.job = Job(fn)
        self.job.progress.connect(lambda p: (self.bar.setRange(0, 100), self.bar.setValue(p)))
        def ok(r):
            self.bar.setRange(0, 100); self.bar.setValue(100); self.status.setText("Done"); done(r)
        def bad(e):
            self.bar.setRange(0, 100); self.status.setText("Error"); QMessageBox.critical(self, "Error", e)
        self.job.done.connect(ok); self.job.fail.connect(bad); self.job.start()

    def set_video(self, p):
        self.video, self.segs, self.clips = p, [], []; self.list.clear()
        self.player.setSource(QUrl.fromLocalFile(p))
    def open_file(self):
        p, _ = QFileDialog.getOpenFileName(self, "Video", "", "Video (*.mp4 *.mkv *.mov *.webm)")
        if p: self.set_video(p)
    def get_url(self):
        if not self.rights.isChecked(): return self.status.setText("Confirm permission first")
        url, folder = self.url.text().strip(), os.path.expanduser("~/Videos/ClipGenius")
        self.busy("Downloading…", lambda p: core.download(url, folder), self.set_video)
    def analyze(self):
        if not self.video: return
        a = (self.video, self.lang.currentData(), self.task.currentData(), self.size.currentText())
        def done(segs):
            self.segs = segs; self.clips = core.find_clips(segs); self.fill()
        self.busy("Transcribing…", lambda p: core.transcribe(*a, p), done)
    def fill(self):
        self.list.clear()
        for c in self.clips:
            it = QListWidgetItem(f"{c['start']:.0f}s–{c['end']:.0f}s  {c['title']}")
            it.setCheckState(Qt.Checked); self.list.addItem(it)
    def pick(self, i):
        if i < 0: return
        c = self.clips[i]; self.start.setValue(c["start"]); self.end.setValue(c["end"])
        self.player.setPosition(int(c["start"] * 1000))
    def apply(self):
        i = self.list.currentRow()
        if i >= 0 and self.end.value() > self.start.value():
            self.clips[i].update(start=self.start.value(), end=self.end.value()); self.fill()
    def toggle(self):
        playing = self.player.playbackState() == QMediaPlayer.PlayingState
        self.player.pause() if playing else self.player.play()
    def tick(self, ms):
        self.seek.setValue(ms)
        i = self.list.currentRow()
        if i >= 0 and ms >= self.clips[i]["end"] * 1000: self.player.pause()
    def export(self):
        todo = [dict(c) for i, c in enumerate(self.clips) if self.list.item(i).checkState() == Qt.Checked]
        folder = QFileDialog.getExistingDirectory(self, "Export to") if todo else ""
        if not folder: return
        video, segs, opt = self.video, self.segs, (self.cap.isChecked(), self.anim.isChecked(), self.vert.isChecked())
        stem = os.path.splitext(os.path.basename(video))[0]
        def work(progress):
            for n, c in enumerate(todo, 1):
                core.export(video, segs, c, os.path.join(folder, f"{stem}_{int(c['start'])}-{int(c['end'])}.mp4"), *opt)
                progress(100 * n // len(todo))
        self.busy("Exporting…", work, lambda r: None)
    def save(self):
        p, _ = QFileDialog.getSaveFileName(self, "Save", "", "Project (*.cgp)")
        if p:
            with open(p, "w", encoding="utf-8") as f:
                json.dump({"video": self.video, "segs": self.segs, "clips": self.clips}, f, ensure_ascii=False)
    def load(self):
        p, _ = QFileDialog.getOpenFileName(self, "Open", "", "Project (*.cgp)")
        if not p: return
        try:
            with open(p, encoding="utf-8") as f: d = json.load(f)
            self.set_video(d["video"]); self.segs, self.clips = d["segs"], d["clips"]; self.fill()
        except Exception as e: QMessageBox.critical(self, "Error", str(e))

if __name__ == "__main__":
    q = QApplication(sys.argv); w = App(); w.show(); sys.exit(q.exec())

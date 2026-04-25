import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import wave
import numpy as np

# Import our custom modules
import lsb
import lsb_plus_minus
import echo_hiding  # uses simplified encode/decode we built

class AudioStegApp:
    def __init__(self, root):
        self.root = root
        self.root.title("AudioSteg Studio")
        self.root.geometry("600x560")
        self.root.configure(bg="#1a1a1a")
        
        self.file_path = ""
        self.save_path = ""
        
        self.setup_styles()
        self.create_widgets()

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("TFrame", background="#1a1a1a")
        style.configure("TLabel", background="#1a1a1a", foreground="#e0e0e0", font=("Helvetica", 11))
        style.configure("Header.TLabel", font=("Helvetica", 18, "bold"), foreground="#ffffff")
        style.configure("TButton", background="#333333", foreground="#ffffff", borderwidth=0, font=("Helvetica", 10))
        style.map("TButton", background=[('active', '#454545')])
        style.configure("Action.TButton", background="#0078d7", foreground="#ffffff")
        style.map("Action.TButton", background=[('active', '#005a9e')])

    def create_widgets(self):
        main_frame = ttk.Frame(self.root, padding="40")
        main_frame.pack(fill="both", expand=True)

        # Header
        ttk.Label(main_frame, text="Audio Steganography", style="Header.TLabel").pack(pady=(0, 30))

        # File Selection
        self.file_btn = ttk.Button(main_frame, text="Select Cover Audio (.wav)", command=self.select_file)
        self.file_btn.pack(fill="x", pady=5)
        self.file_label = ttk.Label(main_frame, text="No file selected", font=("Helvetica", 9))
        self.file_label.pack(pady=(0, 15))

        self.cap_label = ttk.Label(main_frame, text="", font=("Helvetica", 9))
        self.cap_label.pack(anchor="w", pady=(0, 10))

        # Message Input
        ttk.Label(main_frame, text="Secret Message:").pack(anchor="w")
        self.msg_entry = tk.Text(main_frame, height=4, bg="#2d2d2d", fg="#ffffff",
                                 insertbackground="white", borderwidth=0, font=("Helvetica", 10))
        self.msg_entry.pack(fill="x", pady=(5, 15))
        self.msg_entry.bind("<KeyRelease>", lambda _e: self.update_capacity())

        # Method Selection
        ttk.Label(main_frame, text="Select Method:").pack(anchor="w")
        self.method_var = tk.StringVar(value="LSB Substitution")
        method_dropdown = ttk.OptionMenu(main_frame, self.method_var,
                                         "LSB Substitution", "LSB Substitution",
                                         "LSB Matching (±1)", "Echo Hiding")
        method_dropdown.pack(fill="x", pady=(5, 20))
        self.method_var.trace_add("write", lambda *_: self.update_capacity())

        # Action Buttons
        self.exec_btn = ttk.Button(main_frame, text="Process and Save", style="Action.TButton", command=self.process)
        self.exec_btn.pack(fill="x", ipady=10)

        self.decode_btn = ttk.Button(main_frame, text="Decode from Stego Audio", command=self.decode)
        self.decode_btn.pack(fill="x", pady=(12, 0), ipady=8)

        ttk.Label(main_frame, text="Decoded Message:").pack(anchor="w", pady=(18, 0))
        self.decoded_box = tk.Text(main_frame, height=6, bg="#2d2d2d", fg="#ffffff",
                                   insertbackground="white", borderwidth=0, font=("Helvetica", 10))
        self.decoded_box.pack(fill="x", pady=(5, 0))
        self.decoded_box.configure(state="disabled")

    def select_file(self):
        self.file_path = filedialog.askopenfilename(filetypes=[("WAV files", "*.wav")])
        if self.file_path:
            self.file_label.configure(text=self.file_path.split("/")[-1])
            self.update_capacity()

    def update_capacity(self):
        if not self.file_path:
            self.cap_label.configure(text="")
            return
        try:
            with wave.open(self.file_path, 'rb') as w:
                frames = w.readframes(w.getnframes())
                audio_data = np.frombuffer(frames, dtype=np.int16)

            method = self.method_var.get()
            if method in ("LSB Substitution", "LSB Matching (±1)"):
                cap_bytes = max(0, (len(audio_data) // 8) - 1)
            else:  # Echo Hiding
                delay_1 = 100
                min_seg = delay_1 + 10
                usable = max(0, len(audio_data) - 32)
                cap_bits = usable // min_seg
                cap_bytes = max(0, (cap_bits // 8) - 1)
            self.cap_label.configure(text=f"Approx capacity: {cap_bytes} bytes")
        except Exception:
            self.cap_label.configure(text="")

    def process(self):
        if not self.file_path:
            messagebox.showerror("Error", "Please select a cover audio file.")
            return
        
        message = self.msg_entry.get("1.0", tk.END).strip()
        if not message:
            messagebox.showerror("Error", "Message cannot be empty.")
            return

        self.save_path = filedialog.asksaveasfilename(defaultextension=".wav", filetypes=[("WAV files", "*.wav")])
        if not self.save_path:
            return

        try:
            with wave.open(self.file_path, 'rb') as w:
                params = w.getparams()
                frames = w.readframes(params.nframes)
                audio_data = np.frombuffer(frames, dtype=np.int16)

            method = self.method_var.get()
            if method == "LSB Substitution":
                modified = lsb.encode(audio_data, message)
            elif method == "LSB Matching (±1)":
                modified = lsb_plus_minus.encode(audio_data, message)
            else:  # Echo Hiding
                modified = echo_hiding.encode(audio_data, message, alpha=0.1)

            with wave.open(self.save_path, 'wb') as w:
                w.setparams(params)
                w.writeframes(modified.tobytes())

            messagebox.showinfo("Success", f"Stego-file saved successfully at:\n{self.save_path}")
        except Exception as e:
            messagebox.showerror("Processing Error", str(e))

    def decode(self):
        stego_path = filedialog.askopenfilename(filetypes=[("WAV files", "*.wav")])
        if not stego_path:
            return
        try:
            with wave.open(stego_path, 'rb') as w:
                frames = w.readframes(w.getnframes())
                audio_data = np.frombuffer(frames, dtype=np.int16)

            method = self.method_var.get()
            if method == "LSB Substitution":
                msg = lsb.decode(audio_data)
            elif method == "LSB Matching (±1)":
                msg = lsb_plus_minus.decode(audio_data)
            else:  # Echo Hiding
                msg = echo_hiding.decode(audio_data)

            self.decoded_box.configure(state="normal")
            self.decoded_box.delete("1.0", tk.END)
            self.decoded_box.insert("1.0", msg if msg else "[No message found]")
            self.decoded_box.configure(state="disabled")
        except Exception as e:
            messagebox.showerror("Decode Error", str(e))

if __name__ == "__main__":
    root = tk.Tk()
    app = AudioStegApp(root)
    root.mainloop()

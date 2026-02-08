
import tkinter as tk
from tkinter import ttk, messagebox
import yaml
import logging

class SettingsDialog:
    """
    Settings dialog for HandWave Control.
    """
    
    def __init__(self, config_path: str = "config.yaml"):
        """Initialize settings dialog."""
        self.config_path = config_path
        self.logger = logging.getLogger('settings_dialog')
        self.config = self._load_config()
        self.root = None
        
    def _load_config(self):
        """Load configuration."""
        try:
            with open(self.config_path, 'r') as f:
                return yaml.safe_load(f)
        except Exception as e:
            self.logger.error(f"Failed to load config: {e}")
            return {}

    def _save_config(self):
        """Save configuration."""
        try:
            # Update config from UI variables
            self.config['camera']['device_id'] = int(self.camera_id_var.get())
            
            # Ensure ml section exists
            if 'ml' not in self.config:
                self.config['ml'] = {}
            self.config['ml']['use_ml'] = bool(self.use_ml_var.get())
            self.config['ml']['confidence_threshold'] = float(self.confidence_var.get())
            
            # Save to file
            with open(self.config_path, 'w') as f:
                yaml.dump(self.config, f, default_flow_style=False)
            
            messagebox.showinfo("Success", "Settings saved successfully!")
            self.root.destroy()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save settings: {e}")
    
    def run(self):
        """Run the settings dialog."""
        self.root = tk.Tk()
        self.root.title("HandWave Settings")
        self.root.geometry("400x300")
        self.root.resizable(False, False)
        
        # Main frame
        main_frame = ttk.Padding(self.root, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Camera Settings
        ttk.Label(main_frame, text="Camera Settings", font=('Helvetica', 10, 'bold')).pack(anchor='w', pady=(0, 5))
        
        cam_frame = ttk.Frame(main_frame)
        cam_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(cam_frame, text="Device ID:").pack(side=tk.LEFT)
        self.camera_id_var = tk.StringVar(value=str(self.config.get('camera', {}).get('device_id', 0)))
        ttk.Entry(cam_frame, textvariable=self.camera_id_var, width=5).pack(side=tk.LEFT, padx=5)
        
        ttk.Separator(main_frame, orient='horizontal').pack(fill='x', pady=10)
        
        # ML Settings
        ttk.Label(main_frame, text="Machine Learning", font=('Helvetica', 10, 'bold')).pack(anchor='w', pady=(0, 5))
        
        self.use_ml_var = tk.BooleanVar(value=self.config.get('ml', {}).get('use_ml', False))
        ttk.Checkbutton(main_frame, text="Enable ML Detection", variable=self.use_ml_var).pack(anchor='w')
        
        conf_frame = ttk.Frame(main_frame)
        conf_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(conf_frame, text="Confidence Threshold:").pack(side=tk.LEFT)
        self.confidence_var = tk.DoubleVar(value=self.config.get('ml', {}).get('confidence_threshold', 0.7))
        ttk.Scale(conf_frame, from_=0.1, to=1.0, variable=self.confidence_var, orient='horizontal').pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        ttk.Label(conf_frame, textvariable=self.confidence_var).pack(side=tk.LEFT)
        
        ttk.Separator(main_frame, orient='horizontal').pack(fill='x', pady=10)
        
        # Buttons
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=10)
        
        ttk.Button(btn_frame, text="Save", command=self._save_config).pack(side=tk.RIGHT, padx=5)
        ttk.Button(btn_frame, text="Cancel", command=self.root.destroy).pack(side=tk.RIGHT)
        
        self.root.mainloop()

if __name__ == "__main__":
    import argparse
    
    logging.basicConfig(level=logging.INFO)
    
    parser = argparse.ArgumentParser(description='HandWave Settings')
    parser.add_argument('--config', type=str, default='config.yaml', help='Config file path')
    args = parser.parse_args()
    
    SettingsDialog(args.config).run()

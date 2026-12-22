from mp.ui import *

if __name__ == '__main__':
    root = MagiskPatcherUI(show_splash=True)

    # Fix high dpi
    if osname == 'nt':
        # Tell system using self dpi adapt
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
        # Get screen resize scale factor
        scalefactor = ctypes.windll.shcore.GetScaleFactorForDevice(0)
        root.tk.call('tk', 'scaling', scalefactor/75)

    root.update()
    # Keep the compact loading window centered.  The main window is sized and
    # centered by MagiskPatcherUI after the splash finishes.
    centerWindow(root)
    #ctk.set_window_scaling(1.25)

    root.mainloop()

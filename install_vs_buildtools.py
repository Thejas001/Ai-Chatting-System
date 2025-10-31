import os
import subprocess
import sys
import urllib.request

def download_vs_buildtools():
    print("Downloading Visual Studio Build Tools...")
    url = "https://aka.ms/vs/17/release/vs_buildtools.exe"
    filename = "vs_buildtools.exe"
    urllib.request.urlretrieve(url, filename)
    return filename

def install_vs_buildtools(filename):
    print("Installing Visual Studio Build Tools...")
    components = [
        "--quiet",
        "--wait",
        "--norestart",
        "--nocache",
        "--installPath", "C:\\BuildTools",
        "--add", "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
        "--add", "Microsoft.VisualStudio.Component.Windows11SDK.22621"
    ]
    
    subprocess.run([filename] + components, check=True)

def main():
    try:
        filename = download_vs_buildtools()
        install_vs_buildtools(filename)
        print("Visual Studio Build Tools installation completed successfully!")
    except Exception as e:
        print(f"An error occurred: {str(e)}")
        sys.exit(1)
    finally:
        if os.path.exists("vs_buildtools.exe"):
            try:
                os.remove("vs_buildtools.exe")
            except:
                pass

if __name__ == "__main__":
    main()
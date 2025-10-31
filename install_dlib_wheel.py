import os
import sys
import urllib.request
import subprocess

def download_dlib_wheel():
    print("Downloading pre-built dlib wheel...")
    python_version = f"{sys.version_info.major}{sys.version_info.minor}"
    # URL for Windows pre-built wheel
    url = f"https://github.com/MXRRI/dlib/raw/master/wheels/dlib-19.24.99-cp{python_version}-cp{python_version}-win_amd64.whl"
    filename = f"dlib-19.24.99-cp{python_version}-cp{python_version}-win_amd64.whl"
    
    try:
        urllib.request.urlretrieve(url, filename)
        print(f"Successfully downloaded {filename}")
        return filename
    except Exception as e:
        print(f"Error downloading wheel: {str(e)}")
        return None

def install_wheel(wheel_file):
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", wheel_file])
        print("Successfully installed dlib!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"Error installing wheel: {str(e)}")
        return False

def main():
    wheel_file = download_dlib_wheel()
    if wheel_file and os.path.exists(wheel_file):
        success = install_wheel(wheel_file)
        try:
            os.remove(wheel_file)
        except:
            pass
        if success:
            sys.exit(0)
    sys.exit(1)

if __name__ == "__main__":
    main()
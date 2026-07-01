import subprocess
import sys
import os

def initialize_project():
    print("🚀 Initializing Environment...")
    # Install dependencies
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Dependencies installed.")
    except Exception as e:
        print(f"❌ Installation failed: {e}")
    
    # Create template .env
    if not os.path.exists(".env"):
        with open(".env", "w") as f:
            f.write("OPENROUTER_API_KEY=your_key_here")
        print("✅ Created .env template. Please add your OpenRouter key.")
    else:
        print("ℹ️ .env file already exists.")

if __name__ == "__main__":
    initialize_project()
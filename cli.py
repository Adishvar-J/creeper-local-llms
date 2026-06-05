import os
import requests
import sys
import threading
import time
from colorama import init, Fore, Style


init(autoreset=True)


def print_banner():
    print(Fore.LIGHTGREEN_EX + Style.BRIGHT +"""
 ██████╗██████╗ ███████╗███████╗██████╗ ███████╗██████╗ 
██╔════╝██╔══██╗██╔════╝██╔════╝██╔══██╗██╔════╝██╔══██╗
██║     ██████╔╝█████╗  █████╗  ██████╔╝█████╗  ██████╔╝
██║     ██╔══██╗██╔══╝  ██╔══╝  ██╔═══╝ ██╔══╝  ██╔══██╗
╚██████╗██║  ██║███████╗███████╗██║     ███████╗██║  ██║
 ╚═════╝╚═╝  ╚═╝╚══════╝╚══════╝╚═╝     ╚══════╝╚═╝  ╚═╝
        INFERENCE — Local AI. Offline. Yours.
Author: Adi    contact: fbluff@proton.me 
    """)

# print_banner()

def print_help():
    print("""
Commands:
    url                     -> to add server url
    models                  -> view available models
    load <model_name>       -> load a model
    unload                  -> unload current model
    status                  -> check server status
    infer <file_path>       -> run inference on file
    infer text <input>      -> run inference on text
    stop                    -> stop and exit
    help                    -> show this menu
""")

# print_help()

class Url:
    def __init__(self):
        self.url = None

class LoadingAnimation:
    def __init__(self, message="Processing"):
        self.message = message
        self.running = False
        self.thread = None
        self.start_time = None
    
    def animate(self):
        dots = ["⠋","⠙","⠹","⠇","⠼","⠴","⠦","⠧","⠇","⠏"]
        i = 0
        while self.running:
            elapse = time.time() - self.start_time if self.start_time else 0
            sys.stdout.write(f"\r{self.message} {dots[i % len(dots)]} {elapse:.1f}s")
            sys.stdout.flush()
            time.sleep(0.1)
            i += 1
    
    def start(self):
        self.running = True
        self.start_time = time.time()
        self.thread = threading.Thread(target=self.animate)
        self.thread.start()

    def stop(self, final_message=None):
        self.running = False
        self.thread.join() # type: ignore
        elapsed = time.time() - self.start_time if self.start_time else 0
        if final_message:
            sys.stdout.write(f"\r{final_message} ✓ {elapsed:.1f}\n")
        sys.stdout.flush()


url = Url()

def get_models():
    try:
        anim = LoadingAnimation("Fetching models")
        anim.start()
        r = requests.get(f"{url.url}/models")
        r.raise_for_status()
        anim.stop("Models fetched")
        data = r.json()
        print(f"\nAvailable: {', '.join(data['available'])}")
        print(f"Loaded: {data['loaded'] or 'None'}\n")

    except Exception as e:
        anim.stop()
        print(f"Error: {e}")


def get_status():
    try:
        r = requests.get(f"{url.url}/status")
        data = r.json()
        print(f"\nStatus: {'Running' if data['loaded'] else 'Idle'}")
        print(f"Model: {data['model'] or 'None'}\n")
    except Exception as e:
        print(f"Error: {e}")


def load_model(model_name):
    try:
        anim = LoadingAnimation(f"Loading {model_name}")
        anim.start()

        r = requests.post(f"{url.url}/load?model_name={model_name}")
        anim.stop(r.json().get("message","Done"))
    except Exception as e:
        anim.stop()
        print(f"Error: {e}")

def unload_model():
    try:
        anim = LoadingAnimation("Unloading model")
        anim.start()

        r = requests.post(f"{url.url}/unload")
        anim.stop(r.json().get("message", "Done"))
    except Exception as e:
        anim.stop()
        print(f"Error: {e}")

def infer_file(file_path):
    if not os.path.exists(file_path):
        print(f"File not found: {file_path}")
        return
    try:
        anim = LoadingAnimation("Processing")
        anim.start()
        with open(file_path, "rb") as f:
            r = requests.post(f"{url.url}/infer",files={"file": f})
        data = r.json()
        anim.stop("Done")
        print(f"\nResult: {data.get('text') or data.get('result')}\n")
    except Exception as e:
        anim.stop()
        print(f"Error: {e}")


def infer_text(text):
    try:
        anim = LoadingAnimation("Processing")
        anim.start()
        r = requests.post(f"{url.url}/infer",params={"text": text})
        data = r.json()
        anim.stop("Done")
        print(f"\nResult: {data.get('text') or data.get('result')}\n")
    except Exception as e:
        anim.stop()
        print(f"Error: {e}")

# to get custom server urls

def get_url(link):
    try:
        url.url = link
        print(f"{url.url} configured successfully.")
    except Exception as e:
        print(f"Error: {e}")




def main():

    print_banner()
    print_help()
    while True:
        try:
            cmd = input(Fore.LIGHTMAGENTA_EX + "creeper > ").strip().split()
            if not cmd:
                continue

            if cmd[0].lower() == 'stop':
                print("Shutting down Creeper. Goodbye.")
                sys.exit(0)

            elif cmd[0].lower() == 'help':
                print_help()
            elif cmd[0].lower() == 'url':
                if len(cmd) < 2:
                    print("Usage: url <server-address-url>")
                else:
                    get_url(cmd[1])
            
            elif cmd[0].lower() == 'models':
                get_models()
            elif cmd[0].lower() == 'status':
                get_status()
            elif cmd[0].lower() == 'load':
                if len(cmd) < 2:
                    print("Usage: load <model_name>")
                else:
                    load_model(cmd[1])
            elif cmd[0].lower() == 'unload':
                unload_model()
            elif cmd[0].lower() == 'infer':
                if len(cmd) < 2:
                    print("Usage: infer <file_path> or infer text <input>")
                elif cmd[1].lower() == 'text':
                    infer_text(" ".join(cmd[2:]))
                else:
                    infer_file(cmd[1])
            else:
                print(f"Unknown command: {cmd[0]}. Type 'help' for commands.")
        
        except KeyboardInterrupt:
            print("\nUse 'stop' to exit.")




if __name__ == "__main__":
    main()



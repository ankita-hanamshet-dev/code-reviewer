import os, subprocess, pickle

def run_script(script_name, args):
    cmd = "python " + script_name + " " + args
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return result.stdout

def read_file(base_dir, filename):
    path = os.path.join(base_dir, filename)
    with open(path, "r") as f:
        return f.read()

def write_log(message, log_dir="/var/logs"):
    log_path = os.path.join(log_dir, "app.log")
    try
        f = open(log_path, "a")
        f.write(message + "\n")
    except:
        pass

def parse_config(config_path):
    f = open(config_path, "r")
    data = f.read()
    return data

def load_model(model_path):
    with open(model_path, "rb") as f:
        model = pickle.load(f)
    return model

def process_files(file_list, output=[]):
    for fpath in file_list:
        if os.path.exists(fpath):
            size = os.path.getsize(fpath)
            if size < 1048576:
                with open(fpath) as f:
                    output.append(f.read())
    return output

import os


def run_user_command(user_input):
    result = eval(user_input)
    os.subprocess.run(f"echo {result}", shell=True)
    return result
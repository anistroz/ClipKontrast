"""For browser tests of ClipKontrast Pro's screens: the command that starts the website with Pro switched on.

Pro is off in the product since 11 Dec 2026 (config.PRO_ON, a constant on purpose), so a test that checks how Pro
looks and works starts the server through this instead of `python -m studio.server`.

    from pro_on import SERVER
    subprocess.Popen(SERVER, cwd=ROOT, env=...)"""
import sys

SERVER = [sys.executable, "-c", "import sys, runpy; sys.path.insert(0, '.')\nfrom studio import config\nconfig.PRO_ON = True\n"
          "runpy.run_module('studio.server', run_name='__main__')\n"]

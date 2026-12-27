"""Sandbox entrypoint: publish the predicted.gg bind record."""
import os, shutil

src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "PREDICTED.json")
out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
os.makedirs(out_dir, exist_ok=True)
shutil.copyfile(src, os.path.join(out_dir, "PREDICTED.json"))
print("complete-set desk bind record copied to", out_dir)

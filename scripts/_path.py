import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLKIT = os.path.abspath(os.path.join(PKG, "..", "..", "toolkit"))
sys.path[:0] = [os.path.join(PKG, "src"), TOOLKIT]

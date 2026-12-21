import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(PKG, "src"), os.path.join(PKG, "scripts"), os.path.abspath(os.path.join(PKG, "..", "..", "toolkit"))]

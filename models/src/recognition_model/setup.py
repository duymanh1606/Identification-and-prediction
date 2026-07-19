from setuptools import setup
from pybind11.setup_helpers import Pybind11Extension, build_ext

ext_modules = [
    Pybind11Extension(
        "box_area_module",       # Tên module khi import vào Python
        ["SegmentTree.cpp"],         # Tên file C++ của bạn
    ),
]

setup(
    name="box_area_module",
    ext_modules=ext_modules,
    cmdclass={"build_ext": build_ext},
)
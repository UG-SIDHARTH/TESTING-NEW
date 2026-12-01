"""Build script for optional APOLLON C++ numerical extension."""

from pybind11.setup_helpers import Pybind11Extension, build_ext
from setuptools import setup

ext_modules = [
    Pybind11Extension(
        "app.cpp.apollon_cpp",
        ["app/cpp/apollon_kernel.cpp"],
        cxx_std=17,
    ),
]

setup(
    name="apollon-cpp-kernel",
    version="0.1.0",
    ext_modules=ext_modules,
    cmdclass={"build_ext": build_ext},
)

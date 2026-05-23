from setuptools import setup, find_packages

setup(
    name="qbox",
    version="0.1.0",
    description="QEMU Virtual Machine Manager — простой GUI для QEMU",
    author="QBox Project",
    license="MIT",
    packages=find_packages(),
    python_requires=">=3.11",
    install_requires=[
        "PyQt6>=6.6.0",
    ],
    entry_points={
        "console_scripts": [
            "qbox=main:main",
        ],
    },
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Environment :: X11 Applications :: Qt",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Operating System :: POSIX :: Linux",
        "Programming Language :: Python :: 3",
        "Topic :: System :: Emulators",
    ],
)

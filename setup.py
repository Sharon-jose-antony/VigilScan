from setuptools import setup, find_packages

setup(
    name="vigils",  # package name
    version="1.0.0",
    packages=find_packages(),
    install_requires=[   # add dependencies if you use tkinter, watchdog, etc.
        "watchdog"
    ],
    entry_points={
        "console_scripts": [
            "vigils=vigils.main:main",  
            # "vigils" is the command
            # "vigils.main:main" → main.py → main() function
        ],
    },
    author="Your Name",
    description="Vigils - Lightweight Antivirus Tool",
    python_requires=">=3.6",
)

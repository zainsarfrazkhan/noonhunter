"""Setup configuration for noonhunter package."""
from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as f:
    requirements = [
        line.strip() for line in f if line.strip() and not line.startswith("#")
    ]

setup(
    name="noonhunter",
    version="1.0.0",
    author="NoonHunter Contributors",
    description="Ultimate AI-Powered Product Hunter for noon.com UAE",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/zainsarfrazzkhan-commits/noonhunter",
    packages=find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "License :: OSI Approved :: Apache Software License",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.10",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "noonhunter-scraper=scripts.run_scraper:main",
            "noonhunter-tracker=scripts.run_tracker:main",
            "noonhunter-alerts=scripts.run_alerts:main",
        ]
    },
)

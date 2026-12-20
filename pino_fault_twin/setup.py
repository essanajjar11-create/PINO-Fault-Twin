from setuptools import setup, find_packages

setup(
    name="pino_fault_twin",
    version="1.0.0",
    description=(
        "Physics-Informed Neural Operator Digital Twin for Transmission Line "
        "Fault Diagnostics with Zero-Calibration Similitude Transfer"
    ),
    author="Academic Energy Engineering Researcher - Damascus University",
    packages=find_packages(include=["src", "src.*"]),
    python_requires=">=3.9",
    install_requires=[
        "numpy>=1.24.0",
        "scipy>=1.10.0",
        "matplotlib>=3.7.0",
        "scikit-learn>=1.3.0",
        "torch>=2.0.0",
        "pyyaml>=6.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
        ],
    },
    classifiers=[
        "Programming Language :: Python :: 3",
        "Topic :: Scientific/Engineering :: Physics",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "Intended Audience :: Science/Research",
    ],
)

"""Setup configuration for CLI Anything Blog System."""

from setuptools import setup, find_namespace_packages

setup(
    name="cli-anything-blog",
    version="0.1.0",
    description="Stateful CLI harness for Blog System Flask application",
    author="CLI Anything",
    author_email="noreply@cli-anything.dev",
    python_requires=">=3.13",
    packages=find_namespace_packages(include=["cli_anything.*"]),
    install_requires=[
        "click>=8.0.0",
        "requests>=2.28.0",
        "prompt-toolkit>=3.0.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-cov>=4.0.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "cli-anything-blog=cli_anything.blog.blog_cli:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Environment :: Console",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.13",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Utilities",
    ],
    include_package_data=True,
    zip_safe=False,
)
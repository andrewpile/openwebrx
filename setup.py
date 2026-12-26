from glob import glob
from setuptools import find_namespace_packages, setup
from owrx.version import openwebrx_version

setup(
    name="OpenWebRX",
    version=openwebrx_version.lstrip("v"),
    packages=find_namespace_packages(
        include=[
            "owrx*",
            "csdr*",
            "htdocs",
        ]
    ),
    package_data={"htdocs": [f[len("htdocs/") :] for f in glob("htdocs/**/*", recursive=True)]},
    entry_points={"console_scripts": ["openwebrx=owrx.__main__:main"]},
    url="https://www.openwebrx.de/",
    author="Marat Fayzullin",
    author_email="luarvique@gmail.com",
    maintainer="Marat Fayzullin",
    maintainer_email="luarvique@gmail.com",
    license="GAGPL",
    python_requires=">=3.9",
)

from setuptools import find_packages, setup

setup(
    name="dzkj-web-pro",
    version="1.0.0",
    description="DZKJ Web Pro",
    packages=find_packages(),
    include_package_data=True,
    install_requires=["Flask>=3.0.0", "Werkzeug>=3.0.0"],
)

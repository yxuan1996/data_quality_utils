from setuptools import setup, find_packages

 # Read the contents of your README file
with open("README.md", "r", encoding="utf-8") as fh:
     long_description = fh.read()

 # Read the contents of the requirements.txt file
with open('requirements.txt') as f:
     requirements = f.read().splitlines()

setup(
     name="data_quality_utils",
     version="0.3.5",
     author="Sim Yi Xuan",
     description="Utility functions for Data Quality Checks",
     long_description=long_description,
     long_description_content_type="text/markdown",
     url="",
     project_urls={},
     classifiers=[
         "Development Status :: Development",
         "Programming Language :: Python :: 3",
         "Operating System :: OS Independent",
         "Topic :: Benchmarking",
         "License :: OSI Approved :: MIT License",
     ],
     python_requires=">=3.10",
     install_requires=requirements
 )
from setuptools import setup

setup(
    name='media',
    version='0.0.1',
    description='Advantage media extension',
    author='Sergey Belentev',
    author_email='belentev200448@gmail.com',
    license='BSD 2-clause',
    packages=['media',],
    install_requires=[
        'djangorestframework',
        'boto3',
        'pydantic',
    ],
    classifiers=[
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.11',
    ],
)

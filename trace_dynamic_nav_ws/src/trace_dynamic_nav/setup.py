from glob import glob
import os

from setuptools import find_packages, setup


package_name = 'trace_dynamic_nav'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        (os.path.join('share', package_name, 'worlds'), glob('worlds/*')),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
        (os.path.join('share', package_name, 'maps'), glob('maps/*')),
        (os.path.join('share', package_name, 'rviz'), glob('rviz/*')),
    ],
    install_requires=['setuptools', 'PyYAML'],
    zip_safe=True,
    maintainer='xxingxxing',
    maintainer_email='xxingxxing@example.com',
    description='Indoor dynamic obstacle navigation benchmark.',
    license='Apache-2.0',
    entry_points={
        'console_scripts': [
            'moving_obstacle = trace_dynamic_nav.moving_obstacle:main',
            'result_collector = trace_dynamic_nav.result_collector:main',
        ],
    },
)


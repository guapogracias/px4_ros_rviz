from setuptools import setup

package_name = 'kdrone_gz'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
         ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', [
            'launch/simulation.launch.py',
        ]),
        ('share/' + package_name + '/simulation', [
            'simulation/warehouse.sdf',
            'simulation/gui.config',
            'simulation/orchard.world',
            'simulation/drone_sensors_bridge.yaml',
        ]),
        ('share/' + package_name + '/simulation/iris_kdrone', [
            'simulation/iris_kdrone/model.sdf',
        ]),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='kdrone_user',
    maintainer_email='you@example.com',
    description='Drone Gazebo launcher (iris_kdrone).',
    license='BSD-3-Clause',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'drone_simple_motion = kdrone_gz.drone_simple_motion:main',
            'camera_color_detector = kdrone_gz.camera_color_detector:main',
        ],
    },
)



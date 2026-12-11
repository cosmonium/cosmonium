PYTHON=python3
OPTIONS=
# CMake generator used to build the module (Windows only).
# If not specified, the generator used to build Panda3D will be used.
CMAKE_GENERATOR?=

ifneq ($(CMAKE_GENERATOR),)
    override OPTIONS+=--cmake-generator "$(CMAKE_GENERATOR)"
endif

build:
	$(PYTHON) ../tools/p3d_module_builder/build.py $(OPTIONS)

clean:
	@rm -rf build/

.PHONY: build build-manylinux2014 clean

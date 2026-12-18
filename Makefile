PLATFORM=
TARGET_PLATFORM=
PYTHON=python3
SOURCE_TARGET=build
SOURCE_OPTIONS=
OS_SDK=
RELEASE=0
REQUIREMENTS=
PANDA3D_BASE_VERSION=1.11.0
CUSTOM_PANDA3D=1
ifeq ($(CUSTOM_PANDA3D),1)
    EXTRA_INDEX=""
    PANDA3D_VERSION=$(PANDA3D_BASE_VERSION).dev3918
    PANDA3D_VERSION_LONG=$(PANDA3D_VERSION)-g3c852c8d72
else
    EXTRA_INDEX="--extra-index-url https://archive.panda3d.org/simple"
    PANDA3D_VERSION=$(PANDA3D_BASE_VERSION).dev3849
endif

# Test which version of shasum command is available.
SHA512SUM=$(shell command -v shasum >/dev/null 2>&1 && echo "shasum -a 512" || echo "sha512sum")

BASE_VERSION=0.2.1.1
TAG_VERSION=0.3.0
COUNT=$(shell git rev-list --count v$(BASE_VERSION)..HEAD)
SOURCE_DATE_EPOCH=$(shell git log -1 --pretty=%ct)
PYTHONHASHSEED=0

export SOURCE_DATE_EPOCH
export PYTHONHASHSEED

UI_LIST=celestia default


ifneq ($(COUNT),)
  ifeq ($(COUNT),0)
    VERSION="$(TAG_VERSION)"
  else
    VERSION="$(TAG_VERSION).dev$(COUNT)"
  endif
endif

ifeq ($(PLATFORM),)
    ifeq ($(OS),Windows_NT)
        ifeq ($(PROCESSOR_ARCHITEW6432),AMD64)
            PLATFORM=win_amd64
        else
            ifeq ($(PROCESSOR_ARCHITECTURE),AMD64)
                PLATFORM=win_amd64
            endif
            ifeq ($(PROCESSOR_ARCHITECTURE),x86)
                PLATFORM=win32
            endif
        endif
    else
        UNAME_S = $(shell uname -s)
        ifeq ($(UNAME_S),Linux)
            PLATFORM_BASE=linux
            UNAME_P = $(shell uname -p)
            ifeq ($(UNAME_P),x86_64)
               PLATFORM=$(PLATFORM_BASE)_x86_64
           endif
           ifneq ($(filter %86,$(UNAME_P)),)
               PLATFORM=$(PLATFORM_BASE)_i686
           endif
           ifneq ($(filter arm%,$(UNAME_P)),)
               PLATFORM=$(PLATFORM_BASE)_arm
           endif
        endif
        ifeq ($(UNAME_S),Darwin)
            ifeq ($(shell uname -m),arm64)
                PLATFORM=macosx_12_0_arm64
            else
                PLATFORM=macosx_10_12_x86_64
            endif
        endif
    endif
endif

ifeq ($(PLATFORM),win_amd64)
    OS_SDK=8.1
    SOURCE_OPTIONS+=--windows-sdk $(OS_SDK)
endif

ifeq ($(PLATFORM),win32)
    OS_SDK=8.1
    SOURCE_OPTIONS+=--windows-sdk $(OS_SDK)
endif

ifeq ($(PLATFORM),)
    $(error "Unknown platform !")
endif

# Retrieve the library directory for the current platform
LIB_DIR=$(shell $(PYTHON) -m cosmonium.libdir $(PLATFORM))

# macOS platforms are named macosx_<major>_<minor>_<arch>
ifneq ($(filter macosx_%,$(PLATFORM)),)
    ifneq ($(filter %_arm64,$(PLATFORM)),)
        MACOSX_ARCH=arm64
    else ifneq ($(filter %_x86_64,$(PLATFORM)),)
        MACOSX_ARCH=x86_64
    else
        $(error "Unsupported platform $(PLATFORM), the architecture must be arm64 or x86_64")
    endif
    PLATFORM_WORDS=$(subst _, ,$(PLATFORM))
    OS_SDK=$(word 2,$(PLATFORM_WORDS)).$(word 3,$(PLATFORM_WORDS))
    SOURCE_OPTIONS+=--macosx-sdk $(OS_SDK) --macosx-arch $(MACOSX_ARCH)
    # A module referring to the local Panda3D can run from source, but can not be bundled
    ifneq ($(RELEASE),1)
        SOURCE_OPTIONS+=--use-sdk-path
    endif
endif

ifeq ($(TARGET_PLATFORM),)
  TARGET_PLATFORM=$(PLATFORM)
endif

ifeq ($(PANDA3D_TARGET_PLATFORM),)
  ifneq ($(filter macosx_%_x86_64,$(TARGET_PLATFORM)),)
    # The custom Panda3D wheel for Intel is only published for macOS 10.9, which also runs on later versions
    PANDA3D_TARGET_PLATFORM=macosx_10_9_x86_64
  else
    PANDA3D_TARGET_PLATFORM=$(TARGET_PLATFORM)
  endif
endif

PYTHON_ABI=`$(PYTHON) tools/pyversion.py`


ifeq ($(CUSTOM_PANDA3D),1)
    PANDA3D_WHEEL=https://github.com/cosmonium/panda3d/releases/download/cosmonium-v$(PANDA3D_VERSION_LONG)/panda3d-$(PANDA3D_VERSION)+fp64-$(PYTHON_ABI)-$(PANDA3D_TARGET_PLATFORM).whl
else
    PANDA3D_WHEEL="panda3d==$(PANDA3D_VERSION)"
endif

build: build-version build-source update-mo update-ui-mo update-data-mo

build-source:
	$(if $(LIB_DIR),,$(error "Could not determine the library directory for $(PLATFORM)"))
	cd source && "$(MAKE)" $(SOURCE_TARGET) PYTHON="$(PYTHON)" OPTIONS="$(SOURCE_OPTIONS)"
	@mkdir -p $(LIB_DIR)/
ifeq ($(OS),Windows_NT)
	@mv -f source/*.pyd $(LIB_DIR)/
else
	@mv -f source/*.so $(LIB_DIR)/
endif

update-pot:
	@cd po && "$(MAKE)" update-pot

update-po:
	@cd po && "$(MAKE)" update-po

update-mo:
	@cd po && "$(MAKE)" update-mo

update-data-pot:
	@cd data/po && "$(MAKE)" update-pot

update-data-po:
	@cd data/po && "$(MAKE)" update-po

update-data-mo:
	@cd data/po && "$(MAKE)" update-mo

update-ui-pot:
	for ui in $(UI_LIST); do cd config/ui/$$ui/po; "$(MAKE)" update-pot; cd ../../../..; done

update-ui-po:
	for ui in $(UI_LIST); do cd config/ui/$$ui/po; "$(MAKE)" update-po; cd ../../../..; done

update-ui-mo:
	for ui in $(UI_LIST); do cd config/ui/$$ui/po; "$(MAKE)" update-mo; cd ../../../..; done

build-version:
ifneq ($(VERSION),)
	@echo 'Cosmonium version $(VERSION)'
	@echo 'version = $(VERSION)' > cosmonium/buildversion.py
else
	@rm -f cosmonium/buildversion.py
endif

clean:
	@cd source && "$(MAKE)" clean
	@rm -f cosmonium/buildversion.py
ifeq ($(OS),Windows_NT)
	@rm -f $(LIB_DIR)/*.pyd
else
	@rm -f $(LIB_DIR)/*.so
endif

BUILD_REQ:=

ifeq ($(REQUIREMENTS),)
    REQUIREMENTS=source/requirements-$(TARGET_PLATFORM).txt
    BUILD_REQ:=build-req
endif

build-req:
ifneq ($(EXTRA_INDEX),)
	@echo "$(EXTRA_INDEX)" > $(REQUIREMENTS)
else
	@echo > $(REQUIREMENTS)
endif

ifneq ($(PANDA3D_WHEEL),)
	@echo "$(PANDA3D_WHEEL)" >> $(REQUIREMENTS)
else
	@echo panda3d >> $(REQUIREMENTS)
endif

ifneq ($(filter macosx_%_x86_64,$(TARGET_PLATFORM)),)
# pip evaluates environment markers against the host, not the target platform,
# so the arm64-only wheels must be removed when building for x86_64
	@grep -v 'macosx_[0-9_]*_arm64\.whl' requirements.txt >> $(REQUIREMENTS)
else
	@cat requirements.txt >> $(REQUIREMENTS)
endif
	@cat $(REQUIREMENTS)

bapp: build-version $(BUILD_REQ)
	@echo "Building for $(TARGET_PLATFORM)"
	$(PYTHON) setup.py build_apps -p $(TARGET_PLATFORM) -r $(REQUIREMENTS)

bdist: build-version $(BUILD_REQ)
	@echo "Building for $(TARGET_PLATFORM)"
	$(PYTHON) setup.py bdist_apps -p $(TARGET_PLATFORM) -r $(REQUIREMENTS)

bclean:
	rm -rf build/

DIST_FILES=$(patsubst dist/%, %, $(wildcard dist/*.zip dist/*.tar.gz dist/*.exe dist/*.dmg))
shasum:
	cd dist && for file in $(DIST_FILES); do $(SHA512SUM) $$file > $$file.sha512; done

create-manylinux2014:
	docker build -t cosmonium-manylinux2024-builder -f tools/docker/Dockerfile.manylinux2014 tools

build-manylinux2014:
	docker run --rm -v `pwd`:/app cosmonium-manylinux2024-builder /app/tools/build-manylinux2014.sh

release-manylinux2014:
	docker run --rm -v `pwd`:/app cosmonium-manylinux2024-builder /app/tools/release-manylinux2014.sh

tests:
	pytest tests/

.PHONY: build build-req build-source update-mo bapp bdist shasum tests

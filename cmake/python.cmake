# Wheel layout for the Python bindings, used only when scikit-build-core drives
# the build (it defines SKBUILD). The wheel needs the shared C ABI library next
# to the `blitzar` package. The C/C++ SDK install (headers, CMake package)
# belongs to cmake/package.cmake and is not shipped inside the wheel.

if(NOT BLITZAR_BUILD_SHARED)
    message(FATAL_ERROR "Python wheels load the C ABI at runtime; set BLITZAR_BUILD_SHARED=ON")
endif()

install(TARGETS blitzar
    LIBRARY DESTINATION blitzar
    RUNTIME DESTINATION blitzar
    ARCHIVE DESTINATION blitzar
)

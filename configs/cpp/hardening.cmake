# Baseline warnings and hardening (CMake 3.25+). Usage:
#   include(path/to/hardening.cmake)
#   apply_baseline_hardening(my_target)
include_guard(GLOBAL)
cmake_policy(SET CMP0083 NEW) # CPP-SAF-4: PIE link flags
include(CheckCXXCompilerFlag)
include(CheckPIESupported)

check_pie_supported(LANGUAGES CXX) # CPP-SAF-4

function(_baseline_optional_flag target scope flag)
  string(MAKE_C_IDENTIFIER "HAVE_CXX_FLAG${flag}" var)
  check_cxx_compiler_flag("${flag}" ${var})
  if(${var})
    target_compile_options(${target} ${scope} "$<$<CONFIG:Release,RelWithDebInfo,MinSizeRel>:${flag}>")
  endif()
endfunction()

function(apply_baseline_hardening target)
  get_target_property(type ${target} TYPE)
  if(type STREQUAL "INTERFACE_LIBRARY")
    set(scope INTERFACE)
  else()
    set(scope PRIVATE)
  endif()

  # CPP-TOOL-1
  set_target_properties(${target} PROPERTIES
    CXX_STANDARD 20
    CXX_STANDARD_REQUIRED ON
    CXX_EXTENSIONS OFF)

  if(MSVC)
    # CPP-TOOL-3
    target_compile_options(${target} ${scope} /W4 /WX /permissive-)
    # CPP-SAF-5
    target_compile_options(${target} ${scope} /sdl /guard:cf)
    if(NOT type STREQUAL "INTERFACE_LIBRARY" AND NOT type STREQUAL "STATIC_LIBRARY")
      target_link_options(${target} ${scope} /guard:cf)
    endif()
    return()
  endif()

  # CPP-TOOL-3, CPP-PRE-8 (-Wswitch-enum)
  target_compile_options(${target} ${scope}
    -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Wformat=2 -Wimplicit-fallthrough
    -Wswitch-enum -Werror)

  # CPP-SAF-3
  target_compile_definitions(${target} ${scope}
    _GLIBCXX_ASSERTIONS
    _LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_FAST)

  # CPP-SAF-4
  set(release "$<CONFIG:Release,RelWithDebInfo,MinSizeRel>")
  target_compile_options(${target} ${scope}
    "$<${release}:-U_FORTIFY_SOURCE;-D_FORTIFY_SOURCE=3>"
    "$<${release}:-fstack-protector-strong>")
  _baseline_optional_flag(${target} ${scope} -fstack-clash-protection)
  # CPP-SAF-4: added wherever the compiler accepts it (not GCC before 12.0.0)
  _baseline_optional_flag(${target} ${scope} -ftrivial-auto-var-init=zero)
  if(CMAKE_SYSTEM_PROCESSOR MATCHES "^(x86_64|AMD64|amd64|i[3-6]86)$")
    _baseline_optional_flag(${target} ${scope} -fcf-protection=full)
  endif()

  # CPP-SAF-4: -fPIE -pie
  set_target_properties(${target} PROPERTIES POSITION_INDEPENDENT_CODE ON)

  # CPP-SAF-4: ELF linker hardening
  if(NOT WIN32 AND NOT APPLE AND NOT type STREQUAL "STATIC_LIBRARY")
    target_link_options(${target} ${scope}
      "$<${release}:LINKER:-z,relro,-z,now,-z,noexecstack>")
  endif()
endfunction()

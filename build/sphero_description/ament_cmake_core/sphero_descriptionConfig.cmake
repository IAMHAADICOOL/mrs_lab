# generated from ament/cmake/core/templates/nameConfig.cmake.in

# prevent multiple inclusion
if(_sphero_description_CONFIG_INCLUDED)
  # ensure to keep the found flag the same
  if(NOT DEFINED sphero_description_FOUND)
    # explicitly set it to FALSE, otherwise CMake will set it to TRUE
    set(sphero_description_FOUND FALSE)
  elseif(NOT sphero_description_FOUND)
    # use separate condition to avoid uninitialized variable warning
    set(sphero_description_FOUND FALSE)
  endif()
  return()
endif()
set(_sphero_description_CONFIG_INCLUDED TRUE)

# output package information
if(NOT sphero_description_FIND_QUIETLY)
  message(STATUS "Found sphero_description: 2.0.0 (${sphero_description_DIR})")
endif()

# warn when using a deprecated package
if(NOT "" STREQUAL "")
  set(_msg "Package 'sphero_description' is deprecated")
  # append custom deprecation text if available
  if(NOT "" STREQUAL "TRUE")
    set(_msg "${_msg} ()")
  endif()
  # optionally quiet the deprecation message
  if(NOT sphero_description_DEPRECATED_QUIET)
    message(DEPRECATION "${_msg}")
  endif()
endif()

# flag package as ament-based to distinguish it after being find_package()-ed
set(sphero_description_FOUND_AMENT_PACKAGE TRUE)

# include all config extra files
set(_extras "")
foreach(_extra ${_extras})
  include("${sphero_description_DIR}/${_extra}")
endforeach()

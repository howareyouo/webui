"""Implementation package behind build_dataset.py and check_identity.py.

The two scripts in the parent directory are thin CLI wrappers; every function
they use lives here, grouped by concern:

    config     shared constants (URLs, headers, regexes)
    util       small string helpers (console-safe labels, URL cleanup)
    net        image download
    imaging    sharpness / crop / hashing / contact sheet
    faces      face detection and pose checking
    build      candidate collection orchestration and the build loop
    identity   dataset identity check
    sources/   one module per image source
"""

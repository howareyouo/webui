"""Implementation package behind build_dataset.py and check_identity.py.

The two scripts in the parent directory are thin CLI wrappers; every function
they use lives here, grouped by concern:

    source_config  shared constants (URLs, headers, regexes)
    text_utils     small string helpers (console-safe labels, URL cleanup)
    download       image download with size/aspect filtering
    image_ops      sharpness / crop / hashing / contact sheet
    face_ops       face detection and pose checking
    build          candidate collection orchestration and the build loop
    identity_check dataset identity check
    sources/   one module per image source
"""

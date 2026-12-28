0.3.4-dev (unreleased)
======================

Added
-----

* Trackpads now work as usual on macOS: scroll with two fingers to pan in
  any direction, pinch to zoom, or hold Command while scrolling to zoom.
  Mouse wheels work as before.
* BeeRef now warns when a file is already open in another BeeRef window,
  including one of another user, and offers to open it read-only. If a
  file was changed by someone else since it was opened, saving asks
  whether to overwrite it or to save under a new name, and autosave
  leaves the file alone.
* Added autosave. BeeRef now periodically saves the current file on its
  own; the interval and an on/off switch are in Settings ->
  Miscellaneous. A scene that hasn't been saved to a file yet is
  autosaved to a hidden recovery file instead, and BeeRef offers to
  restore it the next time it starts, in case the application didn't
  shut down cleanly.
* Images now remember where they were pulled from. When an image is added
  from a file, dragged in from the web, or pasted from a browser, its
  origin (file path or URL) is saved with the image, shown on hover, and
  can be copied via Images -> Copy Image Source. For web drags this is the
  page/link you dragged, so there's a record of the source even when the
  image itself was taken from the dropped data; for pastes the source is
  read from the ``<img>`` link browsers put on the clipboard.
* Dragging an image from a web browser now works for more sites. When the
  browser hands over a page link instead of the image itself, BeeRef looks
  at the page for the image it references (og:image/twitter:image, or the
  first image on the page) and downloads that. Remote images are now also
  fetched with a browser-like User-Agent so hosts that block unknown
  clients (such as unsplash) work.
* Added View -> Flip View Horizontally (shortcut M), which mirrors the
  whole view horizontally without changing the images themselves. Flipping
  the canvas is a classic trick for spotting drawing errors with fresh
  eyes; press M again to flip back.
* Added the ability to adjust the contrast of images
  (Images -> Change Contrast...). Useful, for example, for turning
  light pencil sketches into clearer line art.
* Added a line art overlay (Images -> Line Art Overlay...) that turns a
  sketch into tinted line art on a transparent background, so it can be
  overlaid on a reference image for comparison. The threshold is picked
  automatically per image (Otsu's method) and, together with the line
  colour, can be adjusted.
* Added Images -> Remove Line Art Overlay, which turns the line art
  overlay off on the selected images and reverts them to their normal
  appearance. The threshold and colour are kept so the overlay can be
  re-applied later with the same settings.
* Added a show/hide toggle for line art overlays (Images -> Show/Hide
  Line Art Overlays, shortcut B, also in the top level of the right-click
  menu) that hides every line art overlay in the scene and shows them
  again on the next press, for flicking the overlays on and off against a
  reference. The overlays stay rendered as line art; only their
  visibility is toggled, and reference images without an overlay are left
  untouched.
* Added a setting to change the default memory limit for individual
  images. If a big image won't load, increase this limit. This
  setting can be overridden by Qt's default environment variable
  QT_IMAGEIO_MAXALLOC
* Display error messages when images can't be loaded from bee files
* Added option to export all images from scene (File -> Export Images)
* Added a confirmation dialog when attempting to close unsaved files.
  The confirmation dialog can be disalbed in:
  Settings -> Miscellaneous -> Confirm when closing an unsaved file
* Add option to arrange by filename (Arrange -> Square (by filename))
* Added a setting to choose the default arrange method on importing
  images in batch.
  (Settings -> Settings -> Images & Items -> Default Arrange Method).
* Added the ability to open image files from command line. If the
  first command line arg is a bee file, it will be opened and all
  further files will be ignored, as previously. If the first argument
  isn't a bee file, all files will be treated as images and inserted
  as if opened with "Insert -> Images".

Fixed
-----

* Fixed a case where adding/importing an image would hang when the image
  contained unsupported exif data (#111)
* Fixed a hang when saving an open bee file that had been removed
  since being opened
* Shortcuts now only trigger once when holding down the key
  combination to avoid inconstistend program states and potential
  crashes (by DarkDefender)
* Fixed a crash when pressing the crop shortcut while dragging an image
  (by DarkDefender)


Changed
-------

* Arrange Horiszontal/Vertical now also sort by filename instead of
  the previous seemingly random behaviour


0.3.3 - 2024-05-05
==================

Added
-----

* Moving the window from within BeeRef now changes to a diffent cursor from
  the default arrow cursor.
* Added a color sampler which can copy colors from images to the
  clipboard in hex format (Images -> Sample Color)
* Added notification when attempting to paste from an empty or
  unusable clipboard
* Added panning via scrollwheel:
  * Scroll wheel + Shift + Ctrl: pan vertically
  * Scroll wheel + Shift: pan horizontally
* Make mouse and mouse wheel controls configurable
  (Settings -> Keyboard & Mouse)


Fixed
-----

* Fixed a crash when pressing the keyboard shortcut for New Scene
  while in the process of doing a rubberband selection.
* The checkmark of the menu entry Images -> Grayscale is now updating
  correctly depending on the selected images.
* Removed black line under marching ants outline of crop mode, which
  would scale with the image and get potentially very thick.
* Fixed a crash when importing images with unsupported exif orientation info
* Fixed threading issue when importing images (causing potential
  hangs/weird behaviour)
* Fixed an intermittent crash when invoking New Scene
* Fixed bee files hanging on to disk space of deleted images (issue #99)
* Fixed Drag @ Drop from pinterest feed (by Randommist)
* Fixed pasted items being inserted behind existing items



0.3.2 - 2024-01-21
==================

Added
-----

* For arranging, a gap between images can now be configured in the
  settings.
* The opacity of images can be changed (Images -> Change Opacity).
* Images can be set to display as grayscale (Images -> Grayscale).
* The scene can now also be exported as SVG
* Keyboard shortcuts can now be edited from within BeeRef (Settings ->
  Keyboard Shortcuts). The KeyboardSettings.ini file will now only
  store values which are changed from the default, since it's no longer
  needed as a reference.
* Settings dialog now displays icons to indicate changes from default
  values


Fixed
-----

* Scene Export: Fix output image size and margins when scene had been
  scaled or moved.
* Scene Export: Selecting filename without file extension now
  automatically appends the extension from the selected filter instead
  of resulting in a confusing error message.
* The exemption from antialias/smoothing for images displayed at large
  zoom now also works on images that are flipped horizontally


Changed
-------

* Improved performance of Select All/Deselect All



0.3.1 - 2023-12-10
==================

Added
-----

* Images can now be stored JPG or PNG inside the bee file. By default,
  small images and images with an alpha channel will be stored as PNG,
  the rest as JPG. In the newly created settings dialog, this
  behaviour can be changed to always use PNG (the former behaviour) or
  always JPG. To apply this behaviour to already saved images in
  existing bee files, you can save them as new files.
* Enabled antialiasing/smoothing. Images that are being displayed at a
  large zoom factor are exempt to make sure that icons, pixel sprites
  etc can be viewed correctly.
* A scene can now be exported to a single image (File -> Export Scene...)
* Alternative way to move the BeeRef window without the title bar:
  View -> Move Window (or press "M")


Changed
-------

* Editing of text items will now be undoable after leaving edit mode
* Empty text items will be deleted after leaving edit mode
* Text edit mode can now be aborted with Escape
* "Save as" will now open pre-select the folder of the currently opened file
* "Save" and "Save as" are now inactive when the scene is empty


Fixed
-----

* Fixed a bug where the binary data of deleted images would still hang
  around in the bee file.
* The shortcut to move the BeeRef window (Ctrl + Alt + Drag)
  now works on an empty scene
* Crash when copying an item from a bee file, opening a new scene and
  pasting the image into it.


0.3.0 - 2023-11-23
==================

Added
-----

* Image cropping (Go to "Transform -> Crop", or press Shift + C)
* Show list of recent files on welcome screen
* Keyboard shortcuts can now be configured via a settings file.
  Go to "Settings -> Open Settings Folder" and edit KeyboardSettings.ini
* Remember window geometry when closing (by David Andrs)

Fixed
-----

* Various typos (by luzpaz)
* Ensure that small items always have an area in the middle for
  moving/editing that doesn't trigger transform actions
* Ensure that the first click to select an item doesn't immediately trigger
  transform actions


0.2.0 - 2021-09-06
==================

Note that bee files from version 0.2.0 won't open in BeeRef 0.1.x.

Added
-----

* You can now add plain text notes and paste text from the clipboard
* You can now open bee files from finder on MacOS (by David Andrs)
* Dragging bee files onto an empty scene will now open them
* Adding the first image(s) to a new scene centers the view

Changed
-------

* Make debug log file less verbose
* The program is now bundled as a single executable file (issue #4)

Fixed
-----

* Hovering over the scale handles of very narrow items now displays
  correct cursor orientation
* Fix a rare crash while displaying selection handles


0.1.1 - 2021-07-18
==================

Changed
-------

* Flipping an image now happens on mouse press instead of mouse release
* About dialog points to new website beeref.org
* Menus and dialogs now have a dark style to match the optics of the canvas

Fixed
-----

* Double click to zoom an item and double-clicking again should now always
  correctly go back to the previous position
* The outline of the rubberband selection now stays the same size
  regardless of zoom


0.1.0 - 2021-07-10
==================

First release!

"use client";

import * as React from "react";

/**
 * Slice-1 stand-in for the old Wix/Base44 resizing Image.
 * Plain <img> passthrough: accepts the old props (fittingType, focalPoint*,
 * originWidth/Height, quality) and ignores the platform-specific ones.
 * Media currently stays hosted on media.base44.com; self-hosting the assets
 * is a later slice, at which point this can become next/image.
 */
const Image = React.forwardRef(
  (
    {
      src,
      alt = "",
      fittingType,
      originWidth,
      originHeight,
      focalPointX,
      focalPointY,
      quality,
      ...props
    },
    ref
  ) => <img ref={ref} src={src} alt={alt} loading="lazy" {...props} />
);

Image.displayName = "Image";

export { Image };

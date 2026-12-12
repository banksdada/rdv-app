"use client";

import * as React from "react";

/**
 * Plain image component (slice-1 stand-in for platform resizing helpers).
 * Plain <img> passthrough: accepts the old props (fittingType, focalPoint*,
 * originWidth/Height, quality) and ignores the platform-specific ones.
 * Media is self-hosted in public/media; this can become next/image later.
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

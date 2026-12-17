import type { HostInstance, ScrollViewInstance } from 'react-native';

/** Scrolls until a part of the content is in view, `gap` below the top; not if it already is. The
 * first `covered` points lie under a header, so what is there isn't in view. */
export function bringIntoView(
  scroller: ScrollViewInstance,
  part: HostInstance,
  gap: number,
  covered = 0,
) {
  const content = scroller.getInnerViewRef();
  if (!content) return;
  scroller.measureInWindow((_x, top, _width, room) =>
    part.measureInWindow((_partX, start, _partWidth, height) => {
      const inView = start >= top + covered && start + height <= top + room;
      // Without a height it isn't shown at all, such as on a later step of a form.
      if (inView || height === 0) return;
      part.measureLayout(content, (_left, y) =>
        scroller.scrollTo({ y: Math.max(y - gap, 0), animated: false }),
      );
    }),
  );
}

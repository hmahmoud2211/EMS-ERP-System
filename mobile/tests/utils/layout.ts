import { ScrollView, TextInput, View } from 'react-native';

type Measure = (x: number, y: number, width: number, height: number) => void;
/** React Native's own test doubles: every view, and the scroll view, share each of them. */
interface Doubles {
  measureInWindow: jest.Mock<void, [Measure]>;
  measureLayout: jest.Mock<void, [unknown, Measure]>;
  getInnerViewRef: jest.Mock<unknown, []>;
  scrollTo: jest.Mock<void, [{ y: number; animated: boolean }]>;
}
const doublesOf = (component: unknown) => (component as { prototype: Doubles }).prototype;

const SCREEN = { top: 100, height: 600 };

/**
 * Jest has no layout. This puts every form field (and form error) at one place: `top` on the
 * screen, which shows 100 to 700, and `inContent` from the start of what scrolls. Returns the
 * scroll view's `scrollTo`. Call `noLayout` after the test.
 */
export function layOut({ top, height = 64, inContent = top }: Record<string, number>) {
  const scroll = doublesOf(ScrollView);
  scroll.getInnerViewRef.mockReturnValue('the content');
  scroll.measureInWindow.mockImplementation(function (this: unknown, tell: Measure) {
    if (this instanceof (ScrollView as unknown as new () => object))
      tell(0, SCREEN.top, 390, SCREEN.height);
    else tell(16, top!, 358, height);
  });
  doublesOf(View).measureLayout.mockImplementation((content, tell) => {
    if (content === 'the content') tell(16, inContent!, 358, height);
  });
  scroll.scrollTo.mockClear();
  return scroll.scrollTo;
}

/** Every text input's `focus`, to see whether something asked for the keyboard. */
export const keyboardFocus = () =>
  (TextInput as unknown as { prototype: { focus: jest.Mock } }).prototype.focus.mockClear();

export function noLayout() {
  const scroll = doublesOf(ScrollView);
  for (const double of [scroll.getInnerViewRef, scroll.measureInWindow, scroll.scrollTo])
    double.mockReset();
  doublesOf(View).measureLayout.mockReset();
}

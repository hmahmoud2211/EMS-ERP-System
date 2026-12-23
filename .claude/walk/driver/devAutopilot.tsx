// AUTOPILOT, for the simulator walk-through only. It is never part of the app: setup.sh copies it
// into the app's copy in WORK, and pilot.py tells it what to do.
// Presses the app's own buttons and types into its own fields, found by their accessibility labels.
import { getDocumentAsync } from 'expo-document-picker';
import { Directory, File, Paths } from 'expo-file-system';
import { router } from 'expo-router';
import { type ComponentRef, useEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import { Alert, type AlertButton, LogBox, View } from 'react-native';
// eslint-disable-next-line
import ScrollCommands from 'react-native/Libraries/Components/ScrollView/ScrollViewCommands';

import { applyDirection, directionMatches, reloadApp } from '@/localization/direction';
import { signOut } from '@/providers/session';
import { onlineManager } from '@tanstack/react-query';
import { savePreferencesNow, usePreferencesStore } from '@/stores/preferencesStore';

type Label = string | { t?: string; o?: Record<string, unknown>; has?: string; starts?: string };
interface Command {
  id?: string;
  action?: string;
  language?: 'en' | 'ar';
  theme?: 'light' | 'dark';
  href?: string;
  label?: Label;
  nth?: number;
  text?: string;
  on?: boolean;
  file?: { name: string; base64: string } | null;
  wait?: number;
}
interface Fiber {
  memoizedProps: Record<string, unknown> | null;
  child: Fiber | null;
  sibling: Fiber | null;
  return: Fiber | null;
  type?: unknown;
  stateNode: ({ current?: Fiber } & { canonical?: { publicInstance?: unknown } }) | null;
}

// Only the deep import above warns; Metro's log still has every warning.
LogBox.ignoreAllLogs();

const errors: string[] = [];
const URL = 'http://127.0.0.1:8099';
let picked: { name: string; base64: string } | null = null;

function rootOf(node: unknown): Fiber {
  const handle = node as Record<string, Fiber | undefined>;
  let fiber = handle.__internalInstanceHandle ?? handle._internalFiberInstanceHandleDEV;
  if (!fiber) throw new Error(`no fiber: ${Object.keys(handle).join(' ')}`);
  while (fiber.return) fiber = fiber.return;
  return fiber.stateNode?.current ?? fiber;
}
function* walk(top: Fiber): Generator<Fiber> {
  const stack: Fiber[] = [top];
  while (stack.length) {
    const fiber = stack.pop()!;
    const props = fiber.memoizedProps;
    if (fiber.sibling && fiber !== top) stack.push(fiber.sibling);
    // A screen that isn't shown: another tab, or under the one on top.
    if (props && props.activityState === 0) continue;
    yield fiber;
    if (fiber.child) stack.push(fiber.child);
  }
}

export function DevAutopilot() {
  const { i18n } = useTranslation();
  const view = useRef<ComponentRef<typeof View>>(null);
  useEffect(() => {
    const alert = Alert.alert;
    // The system's own dialog can't be pressed from here: take the button that confirms.
    Alert.alert = (title: string, message?: string, buttons?: AlertButton[]) => {
      void fetch(`${URL}/alert?title=${encodeURIComponent(`${title} | ${message ?? ''}`)}`);
      const confirm = buttons?.find((button) => button.style !== 'cancel');
      setTimeout(() => confirm?.onPress?.(), 50);
    };
    const texts = (label: Label | undefined) => {
      if (label === undefined) throw new Error('no label');
      if (typeof label === 'string') return (text: string) => text === label;
      const { t, o, has, starts } = label;
      if (t) {
        const wanted = String(i18n.t(t as never, o as never));
        if (has === '') return (text: string) => text.includes(wanted);
        if (starts === '') return (text: string) => text.startsWith(wanted);
        return (text: string) => text === wanted;
      }
      if (has) return (text: string) => text.includes(has);
      return (text: string) => text.startsWith(starts ?? '\u0000');
    };
    const find = (label: Label | undefined, handler: string, nth = -1) => {
      const matches = texts(label);
      const labelled: string[] = [];
      const found: Record<string, unknown>[] = [];
      for (const { memoizedProps: props } of walk(rootOf(view.current))) {
        if (!props || typeof props.accessibilityLabel !== 'string') continue;
        if (typeof props[handler] !== 'function') continue;
        if (labelled.at(-1) !== props.accessibilityLabel) labelled.push(props.accessibilityLabel);
        if (matches(props.accessibilityLabel) && props.disabled !== true) {
          // A component and the ones it is made of share the handler: keep one of them.
          if (found.at(-1)?.[handler] !== props[handler]) found.push(props);
        }
      }
      const props = found.at(nth);
      if (!props) throw new Error(`not found: ${JSON.stringify(label)} among ${labelled.join(' # ')}`);
      return props[handler] as (value?: unknown) => unknown;
    };
    const run = async (command: Command) => {
      const { action, label, nth } = command;
      if (action === 'prefs') {
        if (command.theme) usePreferencesStore.getState().setThemePreference(command.theme);
        const language = command.language;
        if (language) {
          const sameDirection = directionMatches(language);
          usePreferencesStore.getState().setLanguage(language);
          await savePreferencesNow().catch(() => undefined);
          if (!sameDirection) {
            applyDirection(language);
            setTimeout(reloadApp, 500);
          }
        }
      } else if (action === 'signout') await signOut();
      else if (action === 'go') router.push(command.href as never);
      else if (action === 'replace') router.replace(command.href as never);
      else if (action === 'back') router.back();
      else if (action === 'top') router.dismissTo(command.href as never);
      else if (action === 'press') find(label, 'onPress', nth)({ nativeEvent: {}, stopPropagation() {} });
      else if (action === 'type') find(label, 'onChangeText', nth)(command.text ?? '');
      else if (action === 'switch') find(label, 'onValueChange', nth)(command.on ?? true);
      else if (action === 'online') onlineManager.setOnline(command.on ?? true);
      else if (action === 'file') picked = command.file ?? null;
      else if (action === 'scroll') {
        let last: unknown = null;
        for (const fiber of walk(rootOf(view.current)))
          if (fiber.type === 'RCTScrollView' && fiber.memoizedProps?.horizontal !== true)
            last = fiber.stateNode?.canonical?.publicInstance ?? last;
        if (!last) throw new Error('nothing to scroll');
        if (command.text === 'end') ScrollCommands.scrollToEnd(last as never, false);
        else ScrollCommands.scrollTo(last as never, 0, Number(command.text), false);
      } else if (action === 'date') {
        let pick: ((event: unknown, date: Date) => void) | undefined;
        for (const { memoizedProps: props } of walk(rootOf(view.current)))
          if (props?.testID === 'date-field-picker' && props.onValueChange) pick = props.onValueChange as typeof pick;
        if (!pick) throw new Error('no date picker');
        pick({}, new Date(`${command.text}T12:00:00`));
      } else if (action === 'idle') {
        const loading = i18n.t('app.loading');
        const uploading = i18n.t('files.uploading', { share: '' }).trim();
        for (const { memoizedProps: props } of walk(rootOf(view.current))) {
          if (props?.accessibilityLabel === loading) throw new Error('loading');
          if ((props?.accessibilityState as { busy?: boolean })?.busy) throw new Error('busy');
          const text = typeof props?.children === 'string' ? props.children : '';
          if (text.startsWith(uploading)) throw new Error('uploading');
        }
      } else if (action === 'labels') {
        const all = new Set<string>();
        for (const { memoizedProps: props } of walk(rootOf(view.current)))
          if (typeof props?.accessibilityLabel === 'string') all.add(props.accessibilityLabel);
        errors.push([...all].join(' # '));
      } else throw new Error(`unknown action ${action}`);
    };
    let last = '';
    let busy = false;
    const timer = setInterval(() => {
      if (busy) return;
      busy = true;
      void (async () => {
        let id = '';
        try {
          const command = (await (await fetch(`${URL}/step`)).json()) as Command;
          if (!command.id || command.id === last) return;
          id = last = command.id;
          await run(command);
        } catch (error) {
          if (id) errors.push(String(error));
        } finally {
          busy = false;
        }
        if (id) {
          const said = errors.splice(0).join(' || ').slice(0, 6000);
          await fetch(`${URL}/done?id=${id}`, { method: 'POST', body: said }).catch(() => undefined);
        }
      })();
    }, 400);
    return () => {
      clearInterval(timer);
      Alert.alert = alert;
    };
  }, [i18n]);
  return <View ref={view} collapsable={false} />;
}

/** What `pickFiles` calls instead of the system's picker, once a file was given with `file`. */
export async function pickOrAsk(options: Parameters<typeof getDocumentAsync>[0]) {
  if (!picked) return getDocumentAsync(options);
  const folder = new Directory(Paths.cache, 'DocumentPicker');
  if (!folder.exists) folder.create({ intermediates: true });
  const file = new File(folder, picked.name);
  await file.write(picked.base64, { encoding: 'base64' });
  return {
    canceled: false as const,
    assets: [{ uri: file.uri, name: picked.name, size: file.size, mimeType: undefined, lastModified: 0 }],
  };
}

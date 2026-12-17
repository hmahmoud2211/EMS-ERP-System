import { fireEvent, screen } from '@testing-library/react-native';
import { StyleSheet } from 'react-native';

import {
  ActionList,
  AppAvatar,
  AppCard,
  AppText,
  DetailRow,
  FormSection,
  IdentityHeader,
  initialsOf,
  ListItem,
  SectionHeader,
  StatusBadge,
} from '@/components';
import { isolateLtr } from '@/localization';
import { darkTokens } from '@/theme/tokens/dark';
import { lightTokens } from '@/theme/tokens/light';
import { glyphOf } from '@tests/utils/icons';
import { renderWithProviders } from '@tests/utils/renderWithProviders';

const hidden = { includeHiddenElements: true };

describe('initialsOf', () => {
  it('takes the first letter of the first two words', () => {
    expect(initialsOf('test user (synthetic)')).toBe('TU');
    expect(initialsOf('  Demo  ')).toBe('D');
    expect(initialsOf('مستخدم تجريبي')).toBe('مت');
    expect(initialsOf('المطور العقاري')).toBe('مع');
    expect(initialsOf('')).toBe('');
  });
});

describe('AppAvatar', () => {
  it('is decorative: the name beside it is what screen readers read', async () => {
    await renderWithProviders(<AppAvatar name="Test User" />);

    expect(screen.queryByText('TU')).toBeNull();
    expect(screen.getByText('TU', hidden)).toBeTruthy();
  });
});

describe('StatusBadge', () => {
  it('reads out as a status, never as a colour alone', async () => {
    await renderWithProviders(<StatusBadge label="Active" tone="success" />);
    expect(screen.getByLabelText('Status: Active')).toBeOnTheScreen();
  });

  it('in Arabic too', async () => {
    await renderWithProviders(<StatusBadge label="نشط" />, { language: 'ar' });
    expect(screen.getByLabelText('الحالة: نشط')).toBeOnTheScreen();
  });
});

describe('ListItem', () => {
  it('is a button with a chevron when it opens something', async () => {
    const onPress = jest.fn();
    await renderWithProviders(<ListItem title="Users" subtitle="12 active" onPress={onPress} />);

    await fireEvent.press(screen.getByRole('button', { name: 'Users, 12 active' }));
    expect(onPress).toHaveBeenCalledTimes(1);
    expect(screen.getByText('12 active')).toBeOnTheScreen();
    expect(screen.getByText(glyphOf('chevron-right'), hidden)).toBeTruthy();
  });

  it('reads out a value in Arabic with an Arabic comma, or the name it is given', async () => {
    await renderWithProviders(
      <>
        <ListItem title="الإصدار" value="1.0" onPress={jest.fn()} />
        <ListItem
          title="Users"
          trailing={<StatusBadge label="Active" />}
          accessibilityLabel="Users, Active"
          onPress={jest.fn()}
        />
      </>,
      { language: 'ar' },
    );

    expect(screen.getByRole('button', { name: 'الإصدار، 1.0' })).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Users, Active' })).toBeOnTheScreen();
  });

  it('is plain text, without a chevron, when it opens nothing', async () => {
    await renderWithProviders(<ListItem title="Version" value="1.0.0" />);

    expect(screen.queryByRole('button')).toBeNull();
    expect(screen.getByText('1.0.0')).toBeOnTheScreen();
    expect(screen.queryByText(glyphOf('chevron-right'), hidden)).toBeNull();
  });

  it('as an option, marks the chosen one with a check and no chevron', async () => {
    await renderWithProviders(
      <>
        <ListItem title="English" selected onPress={jest.fn()} />
        <ListItem title="Arabic" selected={false} onPress={jest.fn()} />
      </>,
    );

    expect(screen.getByRole('button', { name: 'English', selected: true })).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Arabic', selected: false })).toBeOnTheScreen();
    expect(screen.getAllByText(glyphOf('check'), hidden)).toHaveLength(1);
    expect(screen.queryByText(glyphOf('chevron-right'), hidden)).toBeNull();
  });
});

describe('DetailRow', () => {
  it('shows a dash for a missing value, never a false zero', async () => {
    await renderWithProviders(
      <>
        <DetailRow label="Phone" value={null} />
        <DetailRow label="Email" value="" />
        <DetailRow label="Code" value="DEMO" ltr />
      </>,
    );

    expect(screen.getAllByText('—')).toHaveLength(2);
    // Isolated left to right, so it never reorders inside Arabic text.
    expect(screen.getByText('\u2066DEMO\u2069')).toBeOnTheScreen();
  });
});

describe('AppCard', () => {
  async function cardStyle(preference: 'light' | 'dark') {
    await renderWithProviders(
      <AppCard>
        <AppText>Body</AppText>
      </AppCard>,
      { preference },
    );
    return StyleSheet.flatten(screen.getByText('Body').parent?.props.style);
  }

  it('lifts with a hairline and a soft shadow in light mode', async () => {
    const style = await cardStyle('light');
    expect(style.shadowOpacity).toBeGreaterThan(0);
    expect(style.borderWidth).toBe(1);
  });

  it('uses a border and the elevated colour in dark mode, where shadows barely show', async () => {
    const style = await cardStyle('dark');
    expect(style.borderWidth).toBeGreaterThan(0);
    expect(style.shadowOpacity).toBeUndefined();
    expect(style.backgroundColor).toBe(darkTokens.colors.surfaceElevated);
  });
});

describe('SectionHeader and FormSection', () => {
  it('heads a group, with one action at the end', async () => {
    const onPress = jest.fn();
    await renderWithProviders(
      <>
        <SectionHeader title="Recent" action={{ label: 'See all', onPress }} />
        <FormSection title="Contact">
          <AppText>Fields</AppText>
        </FormSection>
      </>,
    );

    expect(screen.getByRole('header', { name: 'Recent' })).toBeOnTheScreen();
    expect(screen.getByRole('header', { name: 'Contact' })).toBeOnTheScreen();
    expect(screen.getByText('Fields')).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'See all' }));
    expect(onPress).toHaveBeenCalledTimes(1);
  });

  it('says which group its action belongs to, when several have the same one', async () => {
    const onPress = jest.fn();
    await renderWithProviders(
      <SectionHeader
        title="Skills"
        action={{ label: 'Add', accessibilityLabel: 'Add a skill', onPress }}
      />,
    );
    expect(screen.getByText('Add')).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Add a skill' }));
    expect(onPress).toHaveBeenCalledTimes(1);
  });
});

describe('IdentityHeader', () => {
  it('heads a person’s details with the name, a left-to-right detail, and badges', async () => {
    await renderWithProviders(
      <IdentityHeader name="Dana (synthetic)" detail="dana@example.test">
        <StatusBadge label="Suspended" tone="danger" />
      </IdentityHeader>,
    );
    expect(screen.getByRole('header', { name: 'Dana (synthetic)' })).toBeOnTheScreen();
    expect(screen.getByText(isolateLtr('dana@example.test'))).toBeOnTheScreen();
    expect(screen.getByLabelText('Status: Suspended')).toBeOnTheScreen();
  });
});

describe('ActionList', () => {
  it('lists a record’s actions as buttons, and nothing when there are none', async () => {
    const onPress = jest.fn();
    const view = await renderWithProviders(
      <ActionList
        title="Actions"
        items={[{ key: 'edit', label: 'Edit', icon: 'pencil-outline', onPress }]}
      />,
    );
    await fireEvent.press(screen.getByRole('button', { name: 'Edit' }));
    expect(onPress).toHaveBeenCalled();
    expect(screen.getByText('Actions')).toBeOnTheScreen();

    await view.rerender(<ActionList title="Actions" items={[]} />);
    expect(screen.queryByText('Actions')).not.toBeOnTheScreen();
  });

  it('shows what takes something away in red', async () => {
    const item = (label: string, destructive?: boolean) =>
      ({ key: label, label, icon: 'pencil-outline', destructive, onPress: jest.fn() }) as const;
    await renderWithProviders(
      <ActionList title="Actions" items={[item('Edit'), item('Delete', true)]} />,
    );
    const red = { color: lightTokens.status.danger.fg };
    expect(screen.getByText('Delete')).toHaveStyle(red);
    expect(screen.getByText('Edit')).not.toHaveStyle(red);
  });
});

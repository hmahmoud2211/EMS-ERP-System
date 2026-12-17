import { fireEvent, screen, waitFor } from '@testing-library/react-native';
import { useState } from 'react';
import { I18nManager, ScrollView } from 'react-native';

import { AppTabs, FilterBar, LifecycleBadge, ReasonSheet } from '@/components';
import { renderWithProviders } from '@tests/utils/renderWithProviders';

const TABS = [
  { value: 'mine', label: 'Mine' },
  { value: 'inbox', label: 'To approve', badge: '3' },
] as const;

function Tabs() {
  const [value, setValue] = useState<'mine' | 'inbox'>('mine');
  return <AppTabs tabs={TABS} value={value} onChange={setValue} />;
}

function Filter({ onChange }: { onChange: (value: string | null) => void }) {
  const [value, setValue] = useState<'draft' | 'approved' | null>(null);
  return (
    <FilterBar
      label="Status"
      options={[
        { value: 'draft', label: 'Draft' },
        { value: 'approved', label: 'Approved' },
      ]}
      value={value}
      onChange={(next) => {
        setValue(next);
        onChange(next);
      }}
    />
  );
}

describe('AppTabs', () => {
  it('marks the chosen view and reads out what waits in the others', async () => {
    await renderWithProviders(<Tabs />);
    expect(screen.getByRole('tab', { name: 'Mine' })).toBeSelected();
    await fireEvent.press(screen.getByRole('tab', { name: 'To approve, 3' }));
    expect(screen.getByRole('tab', { name: 'To approve, 3' })).toBeSelected();
    expect(screen.getByRole('tab', { name: 'Mine' })).not.toBeSelected();
  });
});

describe('FilterBar', () => {
  it('starts with all of them, narrows to one, and goes back', async () => {
    const onChange = jest.fn();
    await renderWithProviders(<Filter onChange={onChange} />);
    expect(screen.getByRole('radio', { name: 'Status: All' })).toBeChecked();
    await fireEvent.press(screen.getByRole('radio', { name: 'Status: Draft' }));
    expect(screen.getByRole('radio', { name: 'Status: Draft' })).toBeChecked();
    await fireEvent.press(screen.getByRole('radio', { name: 'Status: All' }));
    expect(onChange.mock.calls).toEqual([['draft'], [null]]);
  });

  it('is as high as its chips beside a list that fills the screen', async () => {
    await renderWithProviders(<Filter onChange={jest.fn()} />);
    expect(screen.root).toHaveStyle({ flexGrow: 0, flexShrink: 0 });
  });

  it.each([
    ['ar', true, 1],
    ['en', false, 0],
  ] as const)('opens at its first chip in %s', async (language, rtl, times) => {
    jest.replaceProperty(I18nManager, 'isRTL', rtl);
    const toEnd = jest.spyOn(ScrollView.prototype, 'scrollToEnd').mockClear();
    await renderWithProviders(<Filter onChange={jest.fn()} />, { language });
    await fireEvent(screen.root!, 'contentSizeChange', 500, 44);
    // Right to left, the end of what scrolls is where the row starts.
    expect(toEnd).toHaveBeenCalledTimes(times);
    jest.restoreAllMocks();
  });
});

describe('LifecycleBadge', () => {
  it('names a status, and shows one it doesn’t know as it came', async () => {
    await renderWithProviders(
      <>
        <LifecycleBadge status="in_review" />
        <LifecycleBadge status="brand_new" />
        <LifecycleBadge status="toString" />
      </>,
    );
    expect(screen.getByText('In review')).toBeOnTheScreen();
    expect(screen.getByText('brand_new')).toBeOnTheScreen();
    expect(screen.getByText('toString')).toBeOnTheScreen();
  });

  it('names it in Arabic', async () => {
    await renderWithProviders(<LifecycleBadge status="approved" />, { language: 'ar' });
    expect(screen.getByText('معتمد')).toBeOnTheScreen();
  });
});

describe('ReasonSheet', () => {
  const sheet = {
    visible: true,
    onClose: () => undefined,
    title: 'Reject this?',
    label: 'Reason',
    confirmLabel: 'Reject',
  };

  it('asks for a reason that is required, and sends it trimmed', async () => {
    const onSubmit = jest.fn().mockResolvedValue(undefined);
    await renderWithProviders(<ReasonSheet {...sheet} required onSubmit={onSubmit} />);
    await fireEvent.press(screen.getByRole('button', { name: 'Reject' }));
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    expect(onSubmit).not.toHaveBeenCalled();
    await fireEvent.changeText(screen.getByLabelText('Reason, required'), '  Too costly ');
    await fireEvent.press(screen.getByRole('button', { name: 'Reject' }));
    await waitFor(() => expect(onSubmit).toHaveBeenCalledWith('Too costly'));
  });

  it('takes no more than the API does', async () => {
    const onSubmit = jest.fn().mockResolvedValue(undefined);
    await renderWithProviders(<ReasonSheet {...sheet} maxLength={5} onSubmit={onSubmit} />);
    await fireEvent.changeText(screen.getByLabelText('Reason'), 'longer');
    await fireEvent.press(screen.getByRole('button', { name: 'Reject' }));
    expect(await screen.findByText(/5 characters/)).toBeOnTheScreen();
    expect(onSubmit).not.toHaveBeenCalled();
  });

  it('sends nothing as null when the reason is optional, and says when it failed', async () => {
    const onSubmit = jest.fn().mockRejectedValue(new Error('synthetic'));
    await renderWithProviders(<ReasonSheet {...sheet} onSubmit={onSubmit} />);
    await fireEvent.press(screen.getByRole('button', { name: 'Reject' }));
    await waitFor(() => expect(onSubmit).toHaveBeenCalledWith(null));
    expect(await screen.findByRole('alert')).toHaveAccessibleName(/Something went wrong/);
  });
});

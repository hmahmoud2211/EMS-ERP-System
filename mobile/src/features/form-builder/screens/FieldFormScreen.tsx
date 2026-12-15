import { useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import {
  CodeAndNames,
  FormCondition,
  FormScreen,
  FormSection,
  FormSelect,
  FormSwitch,
} from '@/components';

import { FieldSettings } from '../components/FieldSettings';
import { useFieldFormScreen } from '../hooks/useFieldFormScreen';

/** One field of a draft form: its type, labels, and settings, and when it shows (D-090). */
export function FieldFormScreen() {
  const { t } = useTranslation();
  const { screen, control, facts, isNew, startsSection, types } = useFieldFormScreen();
  const required = useWatch({ control, name: 'required' });
  const label = (key: 'label' | 'help' | 'title') => ({
    english: t(`formBuilder.${key}En`),
    arabic: t(`formBuilder.${key}Ar`),
  });
  return (
    <FormScreen {...screen}>
      {startsSection && (
        <FormSection title={t('formBuilder.newSection')}>
          <CodeAndNames
            control={control}
            code={null}
            english="title_en"
            arabic="title_ar"
            labels={label('title')}
          />
        </FormSection>
      )}
      <FormSection title={startsSection ? t('formBuilder.firstField') : undefined}>
        <FormSelect
          control={control}
          name="type"
          label={t('formBuilder.type')}
          options={types}
          disabled={!isNew}
          required
        />
        <CodeAndNames
          control={control}
          code={null}
          english="label_en"
          arabic="label_ar"
          labels={label('label')}
        />
        <CodeAndNames
          control={control}
          code={null}
          english="help_en"
          arabic="help_ar"
          labels={label('help')}
        />
      </FormSection>
      <FieldSettings control={control} />
      <FormCondition
        control={control}
        name="visible_when"
        label={t('formBuilder.visible')}
        noneLabel={t('workflows.always')}
        facts={facts}
      />
      <FormSwitch control={control} name="required" label={t('formBuilder.alwaysRequired')} />
      {!required && (
        <FormCondition
          control={control}
          name="required_when"
          label={t('formBuilder.requiredWhen')}
          noneLabel={t('formBuilder.never')}
          facts={facts}
        />
      )}
    </FormScreen>
  );
}

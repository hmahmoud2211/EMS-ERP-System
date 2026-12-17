import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { useBootstrapQuery } from '@/hooks/useBootstrapQuery';
import { useUpdateMeMutation } from '@/hooks/useUpdateMeMutation';
import { useApiForm } from '@/validation/useApiForm';

import { createContactFormSchema } from '../schemas/contactFormSchema';

/** Changes the user's phone; an empty field removes it (PATCH /me, D-083). */
export function useEditContactScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const phone = useBootstrapQuery().data?.user.phone ?? '';
  const update = useUpdateMeMutation();
  const { form, formError, submitWith, unsaved } = useApiForm({
    schema: createContactFormSchema,
    defaultValues: { phone },
    apiFields: ['phone'],
  });
  const save = submitWith(async (values) => {
    await update.mutateAsync({ phone: values.phone || null });
    toast(t('profile.saved'));
    // Opened from a link, the screen has nothing to go back to.
    if (router.canGoBack()) router.back();
    else router.replace(ROUTES.profile);
  });
  return {
    control: form.control,
    save: () => void save(),
    saving: update.isPending,
    unsaved,
    formError,
  };
}

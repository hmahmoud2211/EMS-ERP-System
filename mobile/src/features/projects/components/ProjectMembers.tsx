import { useTranslation } from 'react-i18next';

import type { DataListQuery } from '@/api';
import { ListItem, RelatedGroup } from '@/components';

import type { MemberRead } from '../api/projectsApi';
import { useProjectText } from '../hooks/useProjectText';

export interface ProjectMembersProps {
  query: DataListQuery<MemberRead>;
  /** What a press opens, for whoever chooses who works on it: null keeps them as they are. */
  editing: { onAdd: () => void; onMember: (memberId: string) => void } | null;
}

/** Who works on a project, and what each does in it. */
export function ProjectMembers({ query, editing }: ProjectMembersProps) {
  const { t } = useTranslation();
  const text = useProjectText();
  return (
    <RelatedGroup
      title={t('projects.members.title')}
      query={query}
      empty={t('projects.members.empty')}
      add={editing && { label: t('projects.members.new'), onPress: editing.onAdd }}
      renderItem={(member) => (
        <ListItem
          title={text.person(member)}
          subtitle={member.role ?? undefined}
          icon="account-outline"
          onPress={editing ? () => editing.onMember(member.id) : undefined}
        />
      )}
    />
  );
}

import type { OwnProfileRead } from '../api/profileApi';
import type { PartLinks } from '../utils/partLinks';
import { CertificationsSection, QualificationsSection } from './EducationSections';
import { ExperiencesSection, SkillsSection } from './WorkSections';

type Kind = 'qualifications' | 'certifications' | 'experiences' | 'skills';

export interface CareerSectionsProps {
  career: Pick<OwnProfileRead, Kind>;
  /** The forms of each kind, for whoever may change them. */
  links?: Record<Kind, PartLinks>;
}

/** What somebody brings to the job: qualifications, certificates, experience, and skills. */
export function CareerSections({ career, links }: CareerSectionsProps) {
  return (
    <>
      <QualificationsSection qualifications={career.qualifications} {...links?.qualifications} />
      <CertificationsSection certifications={career.certifications} {...links?.certifications} />
      <ExperiencesSection experiences={career.experiences} {...links?.experiences} />
      <SkillsSection skills={career.skills} {...links?.skills} />
    </>
  );
}

import { IsISO8601, Matches } from 'class-validator';

export class CreateAvailabilityDto {
  @IsISO8601()
  date!: string;

  @Matches(/^([01]\d|2[0-3]):[0-5]\d$/)
  startTime!: string;

  @Matches(/^([01]\d|2[0-3]):[0-5]\d$/)
  endTime!: string;
}

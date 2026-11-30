import { IsISO8601, IsUUID, Matches } from 'class-validator';

export class CreateShiftDto {
  @IsUUID()
  userId!: string;

  @IsUUID()
  restaurantId!: string;

  @IsISO8601()
  date!: string;

  @Matches(/^([01]\d|2[0-3]):[0-5]\d$/)
  startTime!: string;

  @Matches(/^([01]\d|2[0-3]):[0-5]\d$/)
  endTime!: string;
}

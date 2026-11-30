import { IsUUID } from 'class-validator';

export class CreateShiftSwapDto {
  @IsUUID()
  scheduleId!: string;

  @IsUUID()
  targetUserId!: string;
}

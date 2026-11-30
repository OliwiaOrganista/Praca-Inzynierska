import { Module } from '@nestjs/common';
import { NotificationsModule } from '../notifications/notifications.module';
import { ShiftSwapsController } from './shift-swaps.controller';
import { ShiftSwapsService } from './shift-swaps.service';

@Module({
  imports: [NotificationsModule],
  controllers: [ShiftSwapsController],
  providers: [ShiftSwapsService],
})
export class ShiftSwapsModule {}

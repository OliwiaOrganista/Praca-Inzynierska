import { Module } from '@nestjs/common';
import { ConfigModule } from '@nestjs/config';
import { AvailabilitiesModule } from './availabilities/availabilities.module';
import { AuthModule } from './auth/auth.module';
import { CalendarModule } from './calendar/calendar.module';
import { NotificationsModule } from './notifications/notifications.module';
import { PrismaModule } from './prisma/prisma.module';
import { RestaurantsModule } from './restaurants/restaurants.module';
import { SchedulesModule } from './schedules/schedules.module';
import { ShiftSwapsModule } from './shift-swaps/shift-swaps.module';
import { UsersModule } from './users/users.module';

@Module({
  imports: [
    ConfigModule.forRoot({ isGlobal: true }),
    PrismaModule,
    UsersModule,
    AuthModule,
    AvailabilitiesModule,
    RestaurantsModule,
    SchedulesModule,
    ShiftSwapsModule,
    CalendarModule,
    NotificationsModule,
  ],
})
export class AppModule {}

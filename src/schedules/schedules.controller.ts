import { Body, Controller, Delete, Get, Param, Patch, Post, Req, UseGuards } from '@nestjs/common';
import { Roles } from '../common/roles.decorator';
import { RolesGuard } from '../common/roles.guard';
import { JwtAuthGuard } from '../auth/guards/jwt-auth.guard';
import { CreateShiftDto } from './dto/create-shift.dto';
import { SchedulesService } from './schedules.service';

@Controller('schedules')
@UseGuards(JwtAuthGuard, RolesGuard)
export class SchedulesController {
  constructor(private readonly schedulesService: SchedulesService) {}

  @Get()
  async getMySchedule(@Req() req: any) {
    // Pracownik pobiera swój własny grafik na podstawie ID z tokenu JWT
    return this.schedulesService.findByUserId(req.user.id);
  }

  @Get('all')
  @Roles('MANAGER', 'ADMIN')
  getAllSchedules() {
    return this.schedulesService.findAllSchedules();
  }

  @Post()
  @Roles('MANAGER', 'ADMIN')
  async createShift(@Body() createShiftDto: CreateShiftDto) {
    // Tylko Manager i Admin mogą dodać nową zmianę do harmonogramu
    return this.schedulesService.createNewShift(createShiftDto);
  }

  @Patch(':id/publish')
  @Roles('MANAGER', 'ADMIN')
  publish(@Param('id') scheduleId: string) {
    return this.schedulesService.publishSchedule(scheduleId);
  }

  @Delete(':id')
  @Roles('MANAGER', 'ADMIN')
  remove(@Param('id') scheduleId: string) {
    return this.schedulesService.removeSchedule(scheduleId);
  }
}

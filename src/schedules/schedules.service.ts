import { BadRequestException, Injectable, NotFoundException } from '@nestjs/common';
import { PrismaService } from '../prisma/prisma.service';
import { CreateShiftDto } from './dto/create-shift.dto';

@Injectable()
export class SchedulesService {
  constructor(private readonly prisma: PrismaService) {}

  findByUserId(userId: string) {
    return this.prisma.schedule.findMany({
      where: { userId },
      include: { restaurant: { select: { name: true } } },
      orderBy: { date: 'asc' },
    });
  }

  findTeamSchedule(userIds: string[]) {
    return this.prisma.schedule.findMany({
      where: { userId: { in: userIds } },
      include: {
        user: { select: { id: true, firstName: true, lastName: true, email: true, role: true } },
        restaurant: true,
      },
      orderBy: { date: 'asc' },
    });
  }

  findAllSchedules() {
    return this.prisma.schedule.findMany({
      include: {
        user: { select: { id: true, firstName: true, lastName: true, email: true, role: true } },
        restaurant: true,
      },
      orderBy: { date: 'asc' },
    });
  }

  async createNewShift(createShiftDto: CreateShiftDto) {
    const scheduleDate = new Date(createShiftDto.date);
    const conflict = await this.prisma.schedule.findFirst({
      where: {
        userId: createShiftDto.userId,
        restaurantId: createShiftDto.restaurantId,
        date: scheduleDate,
      },
    });

    if (conflict) {
      throw new BadRequestException('Schedule conflict for selected day');
    }

    return this.prisma.schedule.create({
      data: {
        userId: createShiftDto.userId,
        restaurantId: createShiftDto.restaurantId,
        date: scheduleDate,
        startTime: createShiftDto.startTime,
        endTime: createShiftDto.endTime,
        status: 'DRAFT',
      },
    });
  }

  async publishSchedule(scheduleId: string) {
    return this.prisma.schedule.update({
      where: { id: scheduleId },
      data: { status: 'PUBLISHED' },
    });
  }

  async removeSchedule(scheduleId: string) {
    const result = await this.prisma.schedule.deleteMany({ where: { id: scheduleId } });
    if (result.count === 0) {
      throw new NotFoundException('Nie znaleziono zmiany.');
    }
    return result;
  }
}

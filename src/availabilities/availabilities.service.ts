import { BadRequestException, Injectable, NotFoundException } from '@nestjs/common';
import { PrismaService } from '../prisma/prisma.service';
import { CreateAvailabilityDto } from './dto/create-availability.dto';

@Injectable()
export class AvailabilitiesService {
  constructor(private readonly prisma: PrismaService) {}

  listForUser(userId: string) {
    return this.prisma.availability.findMany({
      where: { userId },
      orderBy: [{ date: 'asc' }, { startTime: 'asc' }],
    });
  }

  listAll() {
    return this.prisma.availability.findMany({
      include: {
        user: { select: { id: true, firstName: true, lastName: true, email: true } },
      },
      orderBy: [{ date: 'asc' }, { startTime: 'asc' }],
    });
  }

  create(userId: string, dto: CreateAvailabilityDto) {
    return this.prisma.availability.create({
      data: {
        userId,
        date: this.getDate(dto.date),
        startTime: dto.startTime,
        endTime: dto.endTime,
      },
    });
  }

  async update(userId: string, id: string, dto: CreateAvailabilityDto) {
    const result = await this.prisma.availability.updateMany({
      where: { id, userId },
      data: {
        date: this.getDate(dto.date),
        startTime: dto.startTime,
        endTime: dto.endTime,
      },
    });
    if (result.count === 0) {
      throw new NotFoundException('Nie znaleziono dyspozycji.');
    }

    return this.prisma.availability.findUniqueOrThrow({ where: { id } });
  }

  async remove(userId: string, id: string) {
    const result = await this.prisma.availability.deleteMany({ where: { id, userId } });
    if (result.count === 0) {
      throw new NotFoundException('Nie znaleziono dyspozycji.');
    }
    return result;
  }

  private getDate(dateValue: string) {
    const date = new Date(`${dateValue.slice(0, 10)}T00:00:00.000Z`);
    const today = new Date();
    today.setUTCHours(0, 0, 0, 0);
    if (date < today) {
      throw new BadRequestException('Dyspozycję można zgłosić tylko na dzisiejszy lub przyszły dzień.');
    }
    return date;
  }
}

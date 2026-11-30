import { Injectable, NotFoundException } from '@nestjs/common';
import { Prisma } from '@prisma/client';
import { PrismaService } from '../prisma/prisma.service';
import { NotificationsService } from '../notifications/notifications.service';
import { CreateShiftSwapDto } from './dto/create-shift-swap.dto';

@Injectable()
export class ShiftSwapsService {
  constructor(
    private readonly prisma: PrismaService,
    private readonly notificationsService: NotificationsService,
  ) {}

  createRequest(requesterId: string, dto: CreateShiftSwapDto) {
    return this.prisma.shiftSwapRequest.create({
      data: {
        requesterId,
        scheduleId: dto.scheduleId,
        targetUserId: dto.targetUserId,
      },
    });
  }

  listRequests() {
    return this.prisma.shiftSwapRequest.findMany({
      orderBy: { createdAt: 'desc' },
    });
  }

  async approveRequest(requestId: string, managerId: string) {
    const request = await this.prisma.shiftSwapRequest.findUnique({ where: { id: requestId } });
    if (!request) {
      throw new NotFoundException('Shift swap request not found');
    }

    const updated = await this.prisma.$transaction(async (tx: Prisma.TransactionClient) => {
      await tx.schedule.update({
        where: { id: request.scheduleId },
        data: { userId: request.targetUserId },
      });

      return tx.shiftSwapRequest.update({
        where: { id: requestId },
        data: { status: 'APPROVED' },
      });
    });

    await this.notificationsService.sendShiftSwapApprovedNotification(request.requesterId, managerId, requestId);
    return updated;
  }
}

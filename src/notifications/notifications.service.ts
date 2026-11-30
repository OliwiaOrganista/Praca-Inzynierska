import { Injectable, Logger } from '@nestjs/common';
import * as nodemailer from 'nodemailer';
import { PrismaService } from '../prisma/prisma.service';

@Injectable()
export class NotificationsService {
  private readonly logger = new Logger(NotificationsService.name);

  constructor(private readonly prisma: PrismaService) {}

  async sendSwapApprovedNotification(requesterId: string, managerId: string, requestId: string) {
    return this.sendShiftSwapApprovedNotification(requesterId, managerId, requestId);
  }

  async sendShiftSwapApprovedNotification(requesterId: string, managerId: string, requestId: string) {
    const recipient = await this.prisma.user.findUnique({
      where: { id: requesterId },
      select: { notificationsMuted: true },
    });
    if (recipient?.notificationsMuted) {
      this.logger.log(`Notification muted: request=${requestId}, requester=${requesterId}`);
      return;
    }

    this.logger.log(`Shift swap approved: request=${requestId}, requester=${requesterId}, manager=${managerId}`);
    await this.sendMailStub('notification@example.com', 'Twoj wniosek o zamiane zmian zostal zaakceptowany', 'Sprawdz aplikacje, aby zobaczyc zaktualizowany grafik.');
  }

  private async sendMailStub(to: string, subject: string, text: string) {
    if (!process.env.SMTP_HOST) {
      return;
    }

    const transporter = nodemailer.createTransport({
      host: process.env.SMTP_HOST,
      port: Number(process.env.SMTP_PORT ?? 587),
      secure: false,
      auth: process.env.SMTP_USER && process.env.SMTP_PASS ? {
        user: process.env.SMTP_USER,
        pass: process.env.SMTP_PASS,
      } : undefined,
    });

    await transporter.sendMail({
      from: process.env.SMTP_FROM ?? 'no-reply@example.com',
      to,
      subject,
      text,
    });
  }
}

import { Body, Controller, Get, Post, Req, UseGuards } from '@nestjs/common';
import { JwtAuthGuard } from '../auth/guards/jwt-auth.guard';
import { Roles } from '../common/roles.decorator';
import { RolesGuard } from '../common/roles.guard';
import { CreateShiftSwapDto } from './dto/create-shift-swap.dto';
import { ShiftSwapsService } from './shift-swaps.service';

@Controller('shift-swaps')
@UseGuards(JwtAuthGuard, RolesGuard)
export class ShiftSwapsController {
  constructor(private readonly shiftSwapsService: ShiftSwapsService) {}

  @Post()
  @Roles('EMPLOYEE', 'MANAGER', 'ADMIN')
  create(@Req() req: any, @Body() dto: CreateShiftSwapDto) {
    return this.shiftSwapsService.createRequest(req.user.id, dto);
  }

  @Get()
  @Roles('MANAGER', 'ADMIN')
  list() {
    return this.shiftSwapsService.listRequests();
  }

  @Post('approve')
  @Roles('MANAGER', 'ADMIN')
  approve(@Req() req: any, @Body('requestId') requestId: string) {
    return this.shiftSwapsService.approveRequest(requestId, req.user.id);
  }
}

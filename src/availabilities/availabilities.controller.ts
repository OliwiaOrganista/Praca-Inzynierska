import { Body, Controller, Delete, Get, Param, Patch, Post, Req, UseGuards } from '@nestjs/common';
import { JwtAuthGuard } from '../auth/guards/jwt-auth.guard';
import { Roles } from '../common/roles.decorator';
import { RolesGuard } from '../common/roles.guard';
import { CreateAvailabilityDto } from './dto/create-availability.dto';
import { AvailabilitiesService } from './availabilities.service';

@Controller('availabilities')
@UseGuards(JwtAuthGuard, RolesGuard)
export class AvailabilitiesController {
  constructor(private readonly availabilitiesService: AvailabilitiesService) {}

  @Get()
  @Roles('EMPLOYEE', 'MANAGER', 'ADMIN')
  list(@Req() req: any) {
    return req.user.role === 'EMPLOYEE'
      ? this.availabilitiesService.listForUser(req.user.id)
      : this.availabilitiesService.listAll();
  }

  @Post()
  @Roles('EMPLOYEE')
  create(@Req() req: any, @Body() dto: CreateAvailabilityDto) {
    return this.availabilitiesService.create(req.user.id, dto);
  }

  @Patch(':id')
  @Roles('EMPLOYEE')
  update(@Req() req: any, @Param('id') id: string, @Body() dto: CreateAvailabilityDto) {
    return this.availabilitiesService.update(req.user.id, id, dto);
  }

  @Delete(':id')
  @Roles('EMPLOYEE')
  remove(@Req() req: any, @Param('id') id: string) {
    return this.availabilitiesService.remove(req.user.id, id);
  }
}

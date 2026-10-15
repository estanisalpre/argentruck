// JobSubsystem.cpp
// Estado del trabajo en curso.

#include "Gameplay/Jobs/JobSubsystem.h"
#include "ArgenTruck.h"
#include "Gameplay/Jobs/DeliveryBay.h"
#include "Gameplay/Economy/WalletSubsystem.h"
#include "Engine/GameInstance.h"
#include "Vehicles/TrailerVehicle.h"
#include "Engine/World.h"
#include "World/DayNightCycle.h"

namespace
{
	/** Fecha y hora como en un formulario. Ejemplo: "15/01/2026 14:20". */
	FString FormatFormDate(const FDateTime& Date)
	{
		return FString::Printf(TEXT("%02d/%02d/%04d %02d:%02d"), Date.GetDay(), Date.GetMonth(), Date.GetYear(), Date.GetHour(), Date.GetMinute());
	}

	/** Fecha y hora del reloj del juego, o FDateTime vacío (año 1) si el mapa no tiene reloj. */
	FDateTime GetClockNow(const UObject* WorldContext, float* OutTimeScale = nullptr)
	{
		const ADayNightCycle* Clock = ADayNightCycle::Get(WorldContext);
		if (OutTimeScale)
		{
			*OutTimeScale = Clock ? Clock->GetTimeScale() : 1.f;
		}
		return Clock ? Clock->GetDate() + FTimespan::FromHours(Clock->GetHour()) : FDateTime();
	}
}

bool UJobSubsystem::AcceptContract(FName ContractId, const FCargoContract& Contract, ATrailerVehicle* Trailer, double NowSeconds)
{
	if (HasActiveJob())
	{
		return false;
	}

	ActiveJob = FActiveJob();
	ActiveJob.ContractId = ContractId;
	ActiveJob.Contract = Contract;
	ActiveJob.Stage = EJobStage::PickUp;
	ActiveJob.AcceptedTimeSeconds = NowSeconds;
	ActiveJob.Trailer = Trailer;
	IssueWaybill(Contract.TimeLimitMinutes * 60.0);
	UE_LOG(LogArgenTruck, Log, TEXT("Trabajo aceptado: %s (%s, %.0f kg)"), *ContractId.ToString(),
		*Contract.Cargo.ToString(), Contract.WeightKg);
	return true;
}

double UJobSubsystem::GetSecondsLeft(double NowSeconds) const
{
	const double Limit = ActiveJob.Contract.TimeLimitMinutes * 60.0;
	const double End = ActiveJob.Stage == EJobStage::Delivered ? ActiveJob.DeliveredTimeSeconds : NowSeconds;
	return Limit - (End - ActiveJob.AcceptedTimeSeconds);
}

bool UJobSubsystem::CanCoupleTrailer(const ATrailerVehicle* Trailer) const
{
	if (!Trailer || Trailer->GetJobContractId().IsNone())
	{
		return true;  // semi libre (sin contrato)
	}
	// Semi de un contrato: solo si es el del trabajo en curso y todavía no se entregó.
	return (ActiveJob.Stage == EJobStage::PickUp || ActiveJob.Stage == EJobStage::InTransit)
		&& ActiveJob.Trailer.Get() == Trailer;
}

void UJobSubsystem::OnTrailerCoupled(ATrailerVehicle* Trailer)
{
	if (HasActiveJob() && ActiveJob.Stage == EJobStage::PickUp && ActiveJob.Trailer.Get() == Trailer)
	{
		ActiveJob.Stage = EJobStage::InTransit;
		UE_LOG(LogArgenTruck, Log, TEXT("Trabajo %s: semi enganchado, en viaje"), *ActiveJob.ContractId.ToString());
	}
}

bool UJobSubsystem::OnTrailerUncoupled(ATrailerVehicle* Trailer)
{
	if (ActiveJob.Stage != EJobStage::InTransit || !Trailer || ActiveJob.Trailer.Get() != Trailer)
	{
		return false;
	}
	// Bien estacionado en SU dársena: entregado. La dársena queda ocupada con este semi.
	ADeliveryBay* Bay = ActiveJob.AssignedBay.Get();
	if (Bay && Bay->IsTrailerParked(Trailer))
	{
		ActiveJob.Stage = EJobStage::Delivered;
		ActiveJob.DeliveredTimeSeconds = Trailer->GetWorld()->GetTimeSeconds();
		Bay->SetOccupied(true);
		// Sello de "recibí conforme" en la carta de porte. Ejemplo: "15/01/2026 18:05 - Puerta A5".
		ActiveJob.Waybill.Received = FString::Printf(TEXT("%s - %s"), *FormatFormDate(GetClockNow(Trailer)), *Bay->GetBayLabel().ToString());
		UE_LOG(LogArgenTruck, Log, TEXT("Trabajo %s: entregado en %s"), *ActiveJob.ContractId.ToString(), *Bay->GetBayLabel().ToString());
		return true;
	}
	// Soltado en otro lado: hay que volver a engancharlo (la dársena asignada se mantiene).
	ActiveJob.Stage = EJobStage::PickUp;
	return false;
}

void UJobSubsystem::AssignBay(ADeliveryBay* Bay)
{
	ActiveJob.AssignedBay = Bay;
}

bool UJobSubsystem::IsJobTrailerParkedInBay() const
{
	const ATrailerVehicle* Trailer = ActiveJob.Trailer.Get();
	const ADeliveryBay* Bay = ActiveJob.AssignedBay.Get();
	return ActiveJob.Stage == EJobStage::InTransit && Trailer && Bay && Trailer->IsCoupled() && Bay->IsTrailerParked(Trailer);
}

int64 UJobSubsystem::CompleteJob(int32& OutLateMinutes, int32& OutDiscountPercent)
{
	OutLateMinutes = 0;
	OutDiscountPercent = 0;
	if (ActiveJob.Stage != EJobStage::Delivered)
	{
		return 0;
	}

	// Demora: minutos (o fracción) pasados del plazo al momento de la ENTREGA.
	// Ejemplo: entregado 2:10 tarde -> 3 min.
	const double Left = GetSecondsLeft(ActiveJob.DeliveredTimeSeconds);
	OutLateMinutes = Left < 0.0 ? FMath::CeilToInt(-Left / 60.0) : 0;
	const double Factor = FMath::Max(0.0, 1.0 - ActiveJob.Contract.LatePenaltyPerMinute * OutLateMinutes);
	OutDiscountPercent = FMath::RoundToInt((1.0 - Factor) * 100.0);
	const int64 Paid = FMath::RoundToInt64(ActiveJob.Contract.PayARS * Factor);

	if (UWalletSubsystem* Wallet = GetGameInstance()->GetSubsystem<UWalletSubsystem>())
	{
		Wallet->AddMoney(Paid);
	}

	// El semi descargado se retira (se lo lleva otro chofer) y la dársena queda libre.
	if (ADeliveryBay* Bay = ActiveJob.AssignedBay.Get())
	{
		Bay->SetOccupied(false);
	}
	if (ATrailerVehicle* Trailer = ActiveJob.Trailer.Get())
	{
		Trailer->Destroy();
	}
	UE_LOG(LogArgenTruck, Log, TEXT("Trabajo %s cobrado: $%lld (demora %d min, -%d %%)"), *ActiveJob.ContractId.ToString(),
		Paid, OutLateMinutes, OutDiscountPercent);
	ActiveJob = FActiveJob();
	return Paid;
}

void UJobSubsystem::RestoreJob(FName ContractId, const FCargoContract& Contract, ATrailerVehicle* Trailer, EJobStage Stage,
	double SecondsLeft, ADeliveryBay* Bay, double NowSeconds, const FWaybill& Waybill)
{
	ActiveJob = FActiveJob();
	ActiveJob.ContractId = ContractId;
	ActiveJob.Contract = Contract;
	ActiveJob.Stage = Stage;
	ActiveJob.Trailer = Trailer;
	ActiveJob.AssignedBay = Bay;
	// Se "corre" la hora de aceptación para que el plazo restante sea el guardado.
	// Ejemplo: plazo 25 min, quedaban 12 -> aceptado hace 13 min.
	ActiveJob.AcceptedTimeSeconds = NowSeconds - (Contract.TimeLimitMinutes * 60.0 - SecondsLeft);
	ActiveJob.Waybill = Waybill;
	if (Waybill.Number <= 0)
	{
		IssueWaybill(SecondsLeft);  // partida vieja (sin carta de porte guardada): se emite ahora
	}
	if (Stage == EJobStage::Delivered)
	{
		ActiveJob.DeliveredTimeSeconds = NowSeconds;  // plazo congelado en lo que quedaba
		if (Bay)
		{
			Bay->SetOccupied(true);
		}
	}
	UE_LOG(LogArgenTruck, Log, TEXT("Trabajo %s restaurado (etapa %d, %.0f s de plazo)"), *ContractId.ToString(), (int32)Stage, SecondsLeft);
}

UJobSubsystem* UJobSubsystem::Get(const UObject* WorldContextObject)
{
	const UWorld* World = WorldContextObject ? WorldContextObject->GetWorld() : nullptr;
	const UGameInstance* GI = World ? World->GetGameInstance() : nullptr;
	return GI ? GI->GetSubsystem<UJobSubsystem>() : nullptr;
}

void UJobSubsystem::AdvanceTime(double RealSeconds)
{
	if (ActiveJob.Stage == EJobStage::PickUp || ActiveJob.Stage == EJobStage::InTransit)
	{
		ActiveJob.AcceptedTimeSeconds -= RealSeconds;  // como si se hubiera aceptado antes
	}
}


void UJobSubsystem::IssueWaybill(double SecondsLeft)
{
	// El plazo está en segundos reales; en el reloj del juego pasan TimeScale veces más rápido.
	// Ejemplo: 25 min reales con el reloj x10 = 4 h 10 min de juego.
	float TimeScale = 1.f;
	const FDateTime Now = GetClockNow(GetGameInstance()->GetWorld(), &TimeScale);
	ActiveJob.Waybill.Number = ++LastWaybillNumber;
	ActiveJob.Waybill.Issued = FormatFormDate(Now);
	ActiveJob.Waybill.Deadline = FormatFormDate(Now + FTimespan::FromSeconds(SecondsLeft * TimeScale));
	ActiveJob.Waybill.Received.Reset();
}

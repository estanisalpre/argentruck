// SignFontLibrary.cpp
// Fuente "offline" de los carteles: 256 lugares (uno por código Latin-1), cada uno con su rectángulo en la textura.

#include "UI/SignFontLibrary.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Dom/JsonObject.h"
#include "Engine/Font.h"
#include "Engine/Texture2D.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "UObject/Package.h"

UFont* USignFontLibrary::BuildOfflineFont(const FString& FontAssetPath, UTexture2D* Atlas, const FString& MetricsJsonPath)
{
	FString JsonText;
	TSharedPtr<FJsonObject> Root;
	if (!Atlas || !FFileHelper::LoadFileToString(JsonText, *MetricsJsonPath)
		|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(JsonText), Root) || !Root.IsValid())
	{
		UE_LOG(LogTemp, Error, TEXT("SignFont: falta la textura o no se pudo leer %s"), *MetricsJsonPath);
		return nullptr;
	}
	const TSharedPtr<FJsonObject>* Chars = nullptr;
	if (!Root->TryGetObjectField(TEXT("chars"), Chars))
	{
		UE_LOG(LogTemp, Error, TEXT("SignFont: %s no tiene \"chars\""), *MetricsJsonPath);
		return nullptr;
	}

	// La fuente: nueva o la que ya estaba (se rehace entera).
	UPackage* Package = CreatePackage(*FontAssetPath);
	const FName AssetName(*FPackageName::GetShortName(FontAssetPath));
	UFont* Font = FindObject<UFont>(Package, *AssetName.ToString());
	const bool bNew = Font == nullptr;
	if (bNew)
	{
		Font = NewObject<UFont>(Package, AssetName, RF_Public | RF_Standalone | RF_Transactional);
	}
	Font->Modify();
	Font->FontCacheType = EFontCacheType::Offline;
	Font->IsRemapped = 0;               // sin tabla de reemplazo: el lugar N es el código N
	Font->Kerning = 0;
	Font->EmScale = 1.f;
	Font->ScalingFactor = 1.f;
	Font->Leading = 0.f;
	Font->Ascent = static_cast<float>(Root->GetNumberField(TEXT("ascent_px")));
	Font->Descent = static_cast<float>(Root->GetNumberField(TEXT("descent_px")));
	Font->Textures.Reset();
	Font->Textures.Add(Atlas);

	// Ejemplo: "65": [1290, 8, 62, 135] -> la "A" está en (1290, 8) y mide 62 x 135 px.
	Font->Characters.Reset();
	Font->Characters.SetNum(256);
	int32 Count = 0;
	for (const TPair<FString, TSharedPtr<FJsonValue>>& Pair : (*Chars)->Values)
	{
		const int32 Code = FCString::Atoi(*Pair.Key);
		const TArray<TSharedPtr<FJsonValue>>& Rect = Pair.Value->AsArray();
		if (Code < 0 || Code > 255 || Rect.Num() != 4)
		{
			continue;
		}
		FFontCharacter& Char = Font->Characters[Code];
		Char.StartU = static_cast<int32>(Rect[0]->AsNumber());
		Char.StartV = static_cast<int32>(Rect[1]->AsNumber());
		Char.USize = static_cast<int32>(Rect[2]->AsNumber());
		Char.VSize = static_cast<int32>(Rect[3]->AsNumber());
		Char.TextureIndex = 0;
		Char.VerticalOffset = 0;
		++Count;
	}
	Font->CacheCharacterCountAndMaxCharHeight();
	if (bNew)
	{
		FAssetRegistryModule::AssetCreated(Font);
	}
	Font->MarkPackageDirty();
	Font->PostEditChange();
	UE_LOG(LogTemp, Display, TEXT("SignFont: %s con %d letras (alto de línea %d px)"), *FontAssetPath, Count,
		Font->Characters.Num() > 'H' ? Font->Characters['H'].VSize : 0);
	return Font;
}
